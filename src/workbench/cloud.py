"""Optional project-private read model. AiiDA remains the execution authority."""

import hashlib
import hmac
import json
import os
import re
import ssl
from contextlib import closing
from urllib.parse import urlsplit

MAX_ARTIFACT = 32 * 1024 * 1024
TERMINAL = {"finished", "failed"}


class CloudError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


class ExperimentIndex:
    """One PostgreSQL row per engine request, with verified OBS receipts."""

    def __init__(self, dsn, project):
        from psycopg.conninfo import conninfo_to_dict

        self.project = project
        params = conninfo_to_dict(dsn)
        host = params.get("host", "")
        if host and not host.startswith("/") and host not in {"localhost", "127.0.0.1", "::1"}:
            params.setdefault("sslmode", "verify-full")
        params.setdefault("connect_timeout", 5)
        self.params = params
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS suyan_experiments (
                    project text NOT NULL,
                    request_id text NOT NULL,
                    process_uuid uuid,
                    status jsonb NOT NULL,
                    archived jsonb NOT NULL DEFAULT '{}',
                    created_at timestamptz NOT NULL DEFAULT now(),
                    PRIMARY KEY (project, request_id)
                )""")
            db.execute("""CREATE INDEX IF NOT EXISTS suyan_process
                          ON suyan_experiments(project, process_uuid)""")
            db.execute("""CREATE INDEX IF NOT EXISTS suyan_history
                          ON suyan_experiments(project, created_at DESC)""")

    def connect(self):
        import psycopg
        return psycopg.connect(**self.params)

    def history(self):
        with self.connect() as db:
            rows = db.execute("""
                SELECT request_id, process_uuid, status->>'state' FROM suyan_experiments
                WHERE project=%s ORDER BY created_at DESC LIMIT 30""", (self.project,)).fetchall()
        return [{"request_id": rid, "process_uuid": str(uid) if uid else None, "state": state}
                for rid, uid, state in rows]

    def record(self, status):
        from psycopg.types.json import Jsonb

        process = status.get("process") or {}
        with self.connect() as db:
            # Prevent an older concurrent poll from replacing a terminal snapshot.
            row = db.execute("""
                INSERT INTO suyan_experiments AS e (project,request_id,process_uuid,status)
                VALUES (%s,%s,%s,%s)
                ON CONFLICT (project,request_id) DO UPDATE
                    SET process_uuid=excluded.process_uuid, status=excluded.status
                WHERE e.status->>'state' NOT IN ('finished','failed')
                  AND (excluded.status->>'state' IN ('finished','failed')
                       OR (excluded.status->>'updated_at' >= e.status->>'updated_at'
                           AND NOT (e.status->>'state'='running'
                                    AND excluded.status->>'state' IN ('submitted','accepted'))))
                RETURNING status, archived""",
                (self.project, status["request_id"], process.get("uuid"), Jsonb(status))).fetchone()
        return row or self.lookup(status["request_id"])

    def lookup(self, rid):
        with self.connect() as db:
            row = db.execute("""SELECT status, archived FROM suyan_experiments
                                WHERE project=%s AND request_id=%s""", (self.project, rid)).fetchone()
        if not row:
            raise CloudError(404, "当前项目没有该实验")
        return row

    def has_process(self, uid):
        with self.connect() as db:
            return db.execute("""SELECT 1 FROM suyan_experiments
                                 WHERE project=%s AND process_uuid=%s LIMIT 1""",
                              (self.project, uid)).fetchone() is not None

    def attach(self, rid, uid, receipt):
        from psycopg.types.json import Jsonb

        with self.connect() as db:
            # Merge on the server, never replace receipts for other outputs.
            row = db.execute("""UPDATE suyan_experiments SET archived = archived || %s
                                WHERE project=%s AND request_id=%s AND NOT (archived ? %s)
                                RETURNING archived""",
                             (Jsonb({uid: receipt}), self.project, rid, uid)).fetchone()
        return (row[0] if row else self.lookup(rid)[1])[uid]


class ProgressCache:
    """Short-lived acceleration only. Never use cached data to authorize a file."""

    def __init__(self, client, project):
        self.client = client
        self.prefix = f"suyan:{project}:progress:"

    def read(self, rid):
        from redis.exceptions import RedisError

        try:
            raw = self.client.get(self.prefix + rid)
            if raw:
                value = json.loads(raw)
                if (isinstance(value, dict) and value.get("request_id") == rid
                        and value.get("state") in ("accepted", "submitted", "running")):
                    return value
        except (RedisError, ValueError, TypeError):
            return None

    def update(self, status):
        from redis.exceptions import RedisError

        key = self.prefix + status["request_id"]
        try:
            if status["state"] in TERMINAL:
                self.client.delete(key)
            else:
                self.client.set(key, json.dumps(status), ex=3)
        except RedisError:
            pass  # The durable write already succeeded.


class ArtifactStore:
    def __init__(self, client, bucket, project):
        self.client = client
        self.bucket = bucket
        self.project = project

    def key(self, uid, digest):
        return f"suyan/{self.project}/{uid}/{digest}"

    def read(self, uid, receipt):
        digest = receipt["sha256"]
        response = self.client.getObject(self.bucket, self.key(uid, digest))
        if response.status != 200:
            raise CloudError(502, "OBS 文件暂不可读取")
        with closing(response.body.response) as stream:
            data = stream.read(MAX_ARTIFACT + 1)
        if (len(data) > MAX_ARTIFACT or len(data) != receipt["bytes"]
                or not hmac.compare_digest(hashlib.sha256(data).hexdigest(), digest)):
            raise CloudError(502, "OBS 文件校验失败，已停止下载")
        return data

    def archive(self, uid, data):
        if len(data) > MAX_ARTIFACT:
            raise CloudError(413, "单个归档文件不能超过 32 MiB")
        digest = hashlib.sha256(data).hexdigest()
        response = self.client.putContent(self.bucket, self.key(uid, digest), data)
        if not 200 <= response.status < 300:
            raise CloudError(502, "OBS 归档失败")
        receipt = {"sha256": digest, "bytes": len(data)}
        self.read(uid, receipt)  # Publish the receipt only after a verified read-back.
        return receipt


class CloudServices:
    def __init__(self, token, index, cache=None, artifacts=None):
        self.token = token
        self.index = index
        self.cache = cache
        self.artifacts = artifacts

    def authorize(self, header):
        if not hmac.compare_digest(header.encode(), ("Bearer " + self.token).encode()):
            raise CloudError(401, "请提供当前比赛项目的访问令牌")

    def record(self, status):
        saved, archived = self.index.record(status)
        if self.cache:
            self.cache.update(saved)
        return {**saved, "archived": archived}

    def close(self):
        if self.cache:
            self.cache.client.close()
        if self.artifacts:
            self.artifacts.client.close()


def from_environment():
    """All cloud services are opt-in. Partial credentials must not disable auth."""
    env = os.environ
    if not any(k.startswith(("SUYAN_RDS_", "SUYAN_REDIS_", "SUYAN_OBS_"))
               or k == "SUYAN_ACCESS_TOKEN" for k in env):
        return None
    token = env.get("SUYAN_ACCESS_TOKEN", "")
    project = env.get("SUYAN_PROJECT", "ict")
    if not re.fullmatch(r"[!-~]{24,512}", token) or not env.get("SUYAN_RDS_DSN"):
        raise ValueError("云模式需要 SUYAN_RDS_DSN 和至少 24 位的 SUYAN_ACCESS_TOKEN")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", project):
        raise ValueError("SUYAN_PROJECT 格式不正确")
    cache = artifacts = None
    if url := env.get("SUYAN_REDIS_URL"):
        from redis import Redis
        from redis.backoff import NoBackoff
        from redis.retry import Retry

        if urlsplit(url).scheme not in ("redis", "rediss"):
            raise ValueError("SUYAN_REDIS_URL 需要 redis:// 或 rediss://")
        cache = ProgressCache(Redis.from_url(url, socket_timeout=1, socket_connect_timeout=1,
                                              retry=Retry(NoBackoff(), 0)), project)
    if any(k.startswith("SUYAN_OBS_") for k in env):
        from obs import ObsClient

        endpoint = env.get("SUYAN_OBS_ENDPOINT", "")
        if not re.fullmatch(r"https://[a-zA-Z0-9.-]+/?", endpoint) or not all(
                env.get(k) for k in ("SUYAN_OBS_BUCKET", "SUYAN_OBS_AK", "SUYAN_OBS_SK")):
            raise ValueError("请配置 SUYAN_OBS_ENDPOINT（HTTPS）、SUYAN_OBS_BUCKET、SUYAN_OBS_AK 和 SUYAN_OBS_SK")
        client = ObsClient(access_key_id=env["SUYAN_OBS_AK"], secret_access_key=env["SUYAN_OBS_SK"],
                           security_token=env.get("SUYAN_OBS_SECURITY_TOKEN"), server=endpoint,
                           ssl_verify=True, timeout=15, max_retry_count=1)
        # The pinned SDK's default SSL context disables hostname checking.
        client.context = ssl.create_default_context()
        artifacts = ArtifactStore(client, env["SUYAN_OBS_BUCKET"], project)
    try:
        index = ExperimentIndex(env["SUYAN_RDS_DSN"], project)
    except ImportError:
        raise
    except Exception:
        raise RuntimeError("无法初始化比赛 RDS 实验索引，请核对连接和建表权限") from None
    return CloudServices(token, index, cache, artifacts)
