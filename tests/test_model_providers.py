"""Model selection, key isolation and SDK request shape without paid calls."""

import json

import httpx2
import pytest
from fastapi.testclient import TestClient

from ai4s_demo.app import create_app


SETTINGS = "/api/settings/model"
MAAS_MODEL = "deepseek-v4.1-flash-1017"


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    for prefix in ("DEEPSEEK", "MAAS"):
        for suffix in ("API_KEY", "MODEL"):
            monkeypatch.delenv(f"{prefix}_{suffix}", raising=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_legacy_config_and_independent_provider_keys(isolated):
    directory = isolated / "settings"
    directory.mkdir()
    legacy = directory / "deepseek.json"
    legacy.write_text(json.dumps({"model": "legacy", "api_key": "original-secret"}))
    with TestClient(create_app(isolated)) as client:
        assert client.get(SETTINGS).json()["provider"] == "deepseek"
        switch = client.post(SETTINGS, json={"provider": "maas"}).json()
        assert switch["model"] == MAAS_MODEL and not switch["has_key"]
        assert client.post(SETTINGS + "/test").status_code == 503
        saved = client.post(SETTINGS, json={"provider": "maas", "api_key": "cloud-secret"}).json()
        assert saved["has_key"]
        assert client.post(SETTINGS, json={"provider": "maas", "model": "custom"}).json()["has_key"]
        for invalid in ({"provider": "unknown"}, {"base_url": "https://example.invalid"}):
            assert client.post(SETTINGS, json=invalid).status_code == 422
        for path in (SETTINGS, "/api/health"):
            response = client.get(path)
            assert "original-secret" not in response.text and "cloud-secret" not in response.text
    with TestClient(create_app(isolated)) as client:
        current = client.get(SETTINGS).json()
        assert current["provider"] == "maas" and current["model"] == "custom"
        assert client.post(SETTINGS + "/test?provider=deepseek").status_code == 409
        assert not client.post(SETTINGS, json={"provider": "maas", "remove_key": True}).json()["has_key"]
        assert client.post(SETTINGS, json={"provider": "deepseek"}).json()["model"] == "legacy"
        assert json.loads(legacy.read_text())["api_key"] == "original-secret"


def test_environment_key_is_not_persisted_on_model_edit(isolated, monkeypatch):
    monkeypatch.setenv("MAAS_API_KEY", "environment-secret")
    with TestClient(create_app(isolated)) as client:
        assert client.get(SETTINGS).json()["provider"] == "maas"
        saved = client.post(SETTINGS, json={"provider": "maas", "model": "custom"})
        assert saved.json()["has_key"]
        assert "environment-secret" not in (isolated / "settings/maas.json").read_text()
        assert not client.post(SETTINGS, json={"provider": "deepseek"}).json()["has_key"]


@pytest.mark.parametrize("provider", ["maas", "deepseek"])
def test_real_sdk_request_and_structured_result(isolated, monkeypatch, provider):
    requests = []

    async def simulate(self, request, **kwargs):
        body = json.loads(await request.aread())
        requests.append((str(request.url), request.headers["authorization"], body))
        decision = {"intent": "answer", "reply": "模拟回复"}
        call = {"id": "call_test", "type": "function",
                "function": {"name": "final_result", "arguments": json.dumps(decision)}}
        return httpx2.Response(200, request=request, json={
            "id": "mock", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "message": {"role": "assistant", "content": None, "tool_calls": [call]},
                         "finish_reason": "tool_calls"}],
        })

    monkeypatch.setattr(httpx2.AsyncClient, "send", simulate)
    with TestClient(create_app(isolated)) as client:
        client.post(SETTINGS, json={"provider": provider, "api_key": "mock-key"})
        result = client.post(SETTINGS + "/test")
        assert result.status_code == 200, result.text
        assert result.json()["ok"] and result.json()["usage"]["provider"] == provider
        assert len(requests) == 1
        url, auth, body = requests[0]
        assert auth == "Bearer mock-key"
        assert body["tool_choice"] == "required"
        assert body["tools"][0]["function"]["name"] == "final_result"
        if provider == "maas":
            assert url == "https://api.modelarts-maas.com/openai/v1/chat/completions"
            assert body["model"] == MAAS_MODEL
            assert body["chat_template_kwargs"] == {"thinking": False}
            assert "thinking" not in body and "parallel_tool_calls" not in body
        else:
            assert url == "https://api.deepseek.com/chat/completions"
            assert body["thinking"] == {"type": "disabled"}
            assert "chat_template_kwargs" not in body

        # Exercise the three distinct response contracts through the shared SDK.
        workflow = client.post("/api/workflows", json={"template": "protein"}).json()["draft"]
        declaration = client.post("/api/declaration-drafts", json={"template": "empty"}).json()
        message = {"operation_id": "op-sample", "expected_revision": 0, "message": "解释当前配置"}
        for collection, record in (("workflows", workflow), ("declaration-drafts", declaration)):
            path = f"/api/{collection}/{record['id']}/messages"
            response = client.post(path, json=message)
            assert response.status_code == 200, response.text
            assert response.json()["message"]["usage"]["provider"] == provider
            assert client.post(path, json=message).json()["message"] == response.json()["message"]
        response = client.post("/api/experiments/messages", json={"message": "解释当前配置", "context": {}})
        assert response.json()["usage"]["provider"] == provider
        assert len(requests) == 4
        assert all(target == url and header == auth for target, header, _ in requests)


def test_provider_failure_does_not_expose_key(isolated, monkeypatch):
    async def denied(self, request, **kwargs):
        return httpx2.Response(401, request=request, json={"error": {"message": "denied mock-secret"}})

    monkeypatch.setattr(httpx2.AsyncClient, "send", denied)
    with TestClient(create_app(isolated)) as client:
        client.post(SETTINGS, json={"provider": "maas", "api_key": "mock-secret"})
        result = client.post(SETTINGS + "/test")
        assert result.status_code == 502
        assert "mock-secret" not in result.text
