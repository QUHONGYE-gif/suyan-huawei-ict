"""Storage contract tests with synthetic records. No cloud accounts or AiiDA required."""

import hashlib
import io
import json
import os
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from workbench import cloud, cloud_engine


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for name in list(os.environ):
        if name.startswith("SUYAN_"):
            monkeypatch.delenv(name)


def example(state="finished"):
    return {"request_id": "req-" + str(uuid4()), "state": state,
            "process": {"uuid": str(uuid4())}, "updated_at": "2026-12-13T01:00:00Z",
            "outputs": {"artifacts": {"file": str(uuid4())}} if state == "finished" else None}


def test_cloud_requires_explicit_configuration(monkeypatch):
    assert cloud.from_environment() is None
    monkeypatch.setenv("SUYAN_REDIS_URL", "redis://localhost")
    with pytest.raises(ValueError):
        cloud.from_environment()


def test_no_unscoped_file_or_archive_access():
    index = Mock()
    status = example()
    index.lookup.return_value = (status, {})
    services = cloud.CloudServices("test-token", index, artifacts=Mock())
    fetch = Mock()
    with pytest.raises(cloud.CloudError, match="访问令牌"):
        services.authorize("Bearer unrelated")
    for name in ("files/" + str(uuid4()), "archives/" + str(uuid4()),
                 f"requests/{status['request_id']}/obs/{uuid4()}"):
        with pytest.raises(cloud.CloudError) as error:
            cloud_engine.route(services, fetch, "GET", "/api/engine/" + name, b"")
        assert error.value.status == 404
    fetch.assert_not_called()
    services.artifacts.read.assert_not_called()


def test_obs_readback_and_corrupt_download():
    data = b"generic output"
    client = Mock()
    store = cloud.ArtifactStore(client, "private-bucket", "demo")
    client.putContent.return_value.status = 200
    client.getObject.side_effect = [
        SimpleNamespace(status=200, body=SimpleNamespace(response=io.BytesIO(raw)))
        for raw in [data, b"generic outpuT", b"incomplete"]]
    uid = str(uuid4())
    receipt = store.archive(uid, data)
    assert receipt == {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    with pytest.raises(cloud.CloudError, match="校验失败"):
        store.read(uid, receipt)
    with pytest.raises(cloud.CloudError, match="校验失败"):
        store.archive(uid, data)


def test_cache_outage_and_engine_offline():
    redis = pytest.importorskip("redis")
    cache = Mock()
    cache.get.side_effect = cache.set.side_effect = redis.ConnectionError()
    status = example("running")
    index = Mock()
    index.lookup.return_value = index.record.return_value = (status, {})
    services = cloud.CloudServices("test", index, cloud.ProgressCache(cache, "demo"))
    fetch = Mock(return_value=(200, {}, json.dumps(status).encode()))
    _, result = cloud_engine.progress(services, fetch, status["request_id"])
    assert result["status_source"] == "engine"
    fetch.side_effect = ConnectionRefusedError()
    _, result = cloud_engine.progress(services, fetch, status["request_id"])
    assert result["stale"] and result["status_source"] == "rds"


def test_index_failure_preserves_accepted_request():
    status = example("submitted")
    index = Mock(project="ict")
    index.record.side_effect = RuntimeError("private database error")
    fetch = Mock(return_value=(202, {}, json.dumps(status).encode()))
    code, result = cloud_engine.route(cloud.CloudServices("test", index), fetch, "POST",
                                      "/api/engine/requests", b'{"client_ref":"same-ref"}')
    assert code == 202 and result["index_pending"] and result["request_id"] == status["request_id"]
    assert "private" not in str(result)
    assert json.loads(fetch.call_args.args[2])["client_ref"] == "same-ref"
