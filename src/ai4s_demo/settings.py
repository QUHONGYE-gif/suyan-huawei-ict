"""Server-owned model endpoints and separate credentials for each provider."""

import os
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Literal

from pydantic import Field, SecretStr

from .models import Contract
from .storage import Problem

Provider = Literal["maas", "deepseek"]
PROVIDERS = {
    "maas": {
        "label": "华为云 MaaS",
        "base_url": "https://api.modelarts-maas.com/openai/v1",
        "models": ["deepseek-v4.1-flash-1017"],
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "models": ["deepseek-flash", "deepseek-v4-pro"],
    },
}


class APISettings(Contract):
    # Older clients sent only a DeepSeek model and key.
    provider: Provider = "deepseek"
    model: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9._/-]{1,120}$")
    api_key: SecretStr | None = None
    remove_key: bool = False


class ProviderSettings:
    def __init__(self, store):
        self.store = store
        self._snapshot = ContextVar("model_settings", default=None)

    def _read(self, name):
        try:
            return self.store.read("settings", name)
        except Problem as exc:
            if exc.status != 404:
                raise
            return {}

    def _active(self):
        active = self._read("active").get("provider")
        if active in PROVIDERS:
            return active
        if self._read("deepseek") or os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_MODEL"):
            return "deepseek"
        return "maas"

    def _config(self, provider):
        saved = self._read(provider)
        prefix = "MAAS" if provider == "maas" else "DEEPSEEK"
        return {
            "provider": provider,
            "model": saved.get("model") or os.getenv(prefix + "_MODEL") or PROVIDERS[provider]["models"][0],
            "api_key": saved.get("api_key", os.getenv(prefix + "_API_KEY", "")),
        }

    def private(self):
        with self.store.lock:
            return self._snapshot.get() or self._config(self._active())

    @contextmanager
    def snapshot(self):
        # A proposal and its follow-up review must use the same credentials.
        config = self.private()
        token = self._snapshot.set(config)
        try:
            yield config
        finally:
            self._snapshot.reset(token)

    def public(self):
        with self.store.lock:
            active = self.private().get("provider", "deepseek")
            choices = {}
            for name, spec in PROVIDERS.items():
                config = self._config(name)
                choices[name] = {**spec, "model": config["model"], "has_key": bool(config["api_key"])}
            return {"provider": active, **choices[active], "providers": choices,
                    "thinking": "disabled", "key_storage": "server_private_file_or_environment"}

    def update(self, request):
        with self.store.lock:
            provider = request.provider
            saved = self._read(provider)
            key = request.api_key.get_secret_value().strip() if request.api_key else ""
            if key and (len(key) > 512 or any(c.isspace() for c in key)):
                raise Problem(422, "密钥格式不正确（不包含空白，长度不超过 512）")
            if key and request.remove_key:
                raise Problem(422, "不能同时设置和删除密钥")
            if request.model:
                saved["model"] = request.model
            # Don't copy environment credentials to disk on a model-only edit.
            if request.remove_key:
                saved["api_key"] = ""
            elif key:
                saved["api_key"] = key
            self.store.write("settings", provider, saved)
            self.store.write("settings", "active", {"provider": provider})
            return self.public()
