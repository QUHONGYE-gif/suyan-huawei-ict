"""Authenticated workbench routes for a single project's dedicated engine."""

import json
import re
from urllib.parse import parse_qs, urlsplit

from .cloud import CloudError, TERMINAL

UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
REQUEST = "req-" + UUID


def checked_status(body, rid=None):
    value = json.loads(body)
    if (not re.fullmatch(REQUEST, value["request_id"]) or (rid and value["request_id"] != rid)
            or value["state"] not in ("accepted", "submitted", "running", "finished", "failed")):
        raise CloudError(502, "引擎返回的请求标识或状态不匹配")
    return value


def progress(cloud, fetch, rid):
    if cloud.cache:
        cached = cloud.cache.read(rid)
        if cached:
            return 200, {**cached, "status_source": "redis"}
    previous, archived = cloud.index.lookup(rid)
    if previous["state"] in TERMINAL:
        return 200, {**previous, "archived": archived, "status_source": "rds"}
    try:
        code, _, data = fetch("GET", "/api/engine/requests/" + rid)
    except OSError:
        code = 503
    if code != 200:
        return 200, {**previous, "status_source": "rds", "stale": True}
    return 200, {**cloud.record(checked_status(data, rid)), "status_source": "engine"}


def artifact(cloud, fetch, method, rid, uid, storage):
    status, archived = cloud.index.lookup(rid)
    files = (status.get("outputs") or {}).get("artifacts", {})
    if status["state"] != "finished" or uid not in files.values():
        raise CloudError(404, "该实验没有此产物")
    if storage == "obs":
        if not cloud.artifacts:
            raise CloudError(409, "未配置 OBS")
        if uid in archived:
            if method == "POST":
                return 200, archived[uid]
            return 200, cloud.artifacts.read(uid, archived[uid])
        if method == "GET":
            raise CloudError(404, "产物尚未归档")
    elif method != "GET":
        raise CloudError(405, "只允许读取原始文件")
    code, headers, data = fetch("GET", "/api/engine/files/" + uid)
    if code != 200 or headers.get("content-type", "").split(";")[0] != "application/octet-stream":
        raise CloudError(502, "无法读取原始产物")
    if storage == "files":
        return 200, data
    receipt = cloud.artifacts.archive(uid, data)
    return 201, cloud.index.attach(rid, uid, receipt)


def route(cloud, fetch, method, path, body):
    # Only forward known routes, with canonical IDs. Never pass browser auth to the engine.
    url = urlsplit(path)
    name = url.path.removeprefix("/api/engine/")
    if method == "GET" and name == "history":
        return 200, {"requests": cloud.index.history(), "obs": bool(cloud.artifacts)}
    if method == "GET" and (match := re.fullmatch(f"requests/({REQUEST})", name)):
        return progress(cloud, fetch, match[1])
    if match := re.fullmatch(f"requests/({REQUEST})/(files|obs)/({UUID})", name):
        return artifact(cloud, fetch, method, match[1], match[3], match[2])
    if method == "GET" and name == "decisions":
        rid = parse_qs(url.query).get("request_id", [""])[0]
        if not re.fullmatch(REQUEST, rid):
            raise CloudError(400, "缺少有效的实验编号")
        cloud.index.lookup(rid)
        name += "?request_id=" + rid
    elif method == "GET" and (match := re.fullmatch(f"(?:nodes|trace)/({UUID})", name)):
        if not cloud.index.has_process(match[1]):
            raise CloudError(404, "当前项目没有该过程")
    elif method == "GET" and (name == "health" or re.fullmatch(r"declarations(/[\w-]+/\d+)?", name)):
        pass
    elif method == "POST" and name == "requests":
        try:
            payload = json.loads(body)
            ref = payload["client_ref"]
            if not isinstance(ref, str) or not ref.strip():
                raise ValueError
        except (ValueError, TypeError, KeyError):
            raise CloudError(400, "提交需要有效的 client_ref") from None
        # A retry uses the same engine idempotency key even after a lost response.
        payload["requester"] = {"member_id": cloud.index.project, "display_name": cloud.index.project}
        body = json.dumps(payload).encode()
    elif not (method == "POST" and name == "uploads"):
        raise CloudError(404, "未授权的引擎接口")
    code, _, raw = fetch(method, "/api/engine/" + name, body)
    if code >= 500:
        raise CloudError(503, "引擎暂不可用，请稍后重试")
    if name == "requests" and code == 202:
        status = checked_status(raw)
        try:
            return 202, cloud.record(status)
        except Exception:
            # Do not report a failed submission or silently start a second job.
            return 202, {**status, "index_pending": True}
    return code, json.loads(raw)
