import { api, post } from './api.js';

// Both editors use this dialog. Switching the selector only previews a provider.
export function createModelDialog(root) {
    const $ = id => root.getElementById(id);
    const dialog = $('settings-dialog');
    const provider = $('model-provider');
    const model = $('model-name');
    const key = $('api-key');
    const remove = $('remove-key');
    const result = $('settings-result');
    const error = $('settings-error');
    let saved, busy = false;

    function updateControls() {
        const unchanged = saved.provider === provider.value && saved.model === model.value.trim();
        $('test-api').disabled = busy || !unchanged || !saved.has_key || !!key.value || remove.checked;
        $('save-settings').disabled = busy || !model.value.trim();
        provider.disabled = model.disabled = busy;
        remove.disabled = busy || !saved.providers[provider.value].has_key;
        key.disabled = busy || remove.checked;
        $('settings-close').disabled = busy;
    }

    function preview() {
        const config = saved.providers[provider.value];
        $('model-url').value = config.base_url;
        model.value = config.model;
        $('model-options').replaceChildren(...config.models.map(name => new Option(name, name)));
        $('key-state').textContent = config.has_key ? '已配置（不回显）' : '未配置';
        $('model-hint').textContent = provider.value === 'maas'
            ? '西南-贵阳一 · 使用 MaaS API Key，模型需支持强制工具调用。'
            : '使用 DeepSeek 官方 API Key。';
        key.value = '';
        remove.checked = false;
        error.hidden = true;
        result.textContent = '';
        updateControls();
    }

    async function submit(test) {
        if (busy) return;
        busy = true;
        updateControls();
        error.hidden = true;
        result.textContent = test ? '正在验证模型连接与结构化返回…' : '正在保存…';
        try {
            if (test) {
                const params = new URLSearchParams({ provider: saved.provider, model: saved.model });
                const response = await post('/api/settings/model/test?' + params);
                result.textContent = `${response.message} · ${response.usage.model} · ${response.usage.elapsed_seconds}s`;
            } else {
                saved = await post('/api/settings/model', {
                    provider: provider.value, model: model.value.trim(),
                    api_key: key.value || null, remove_key: remove.checked,
                });
                preview();
                // The workbench keeps both editors mounted when switching views.
                window.dispatchEvent(new CustomEvent('ai4s:model-settings', { detail: saved }));
                result.textContent = `已保存，当前使用 ${saved.label} · ${saved.model}`;
            }
        } catch (e) {
            result.textContent = '';
            error.textContent = e.name === 'TimeoutError' ? '请求超时，请重新打开设置核对。' : e.message;
            error.hidden = false;
        } finally {
            key.value = '';
            busy = false;
            updateControls();
        }
    }

    provider.addEventListener('change', preview);
    $('settings-form').addEventListener('input', () => {
        if (remove.checked) key.value = '';
        result.textContent = '';
        error.hidden = true;
        updateControls();
    });
    $('settings-form').addEventListener('submit', event => {
        event.preventDefault();
        submit(false);
    });
    $('test-api').addEventListener('click', () => submit(true));
    $('settings-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
    dialog.addEventListener('close', () => { key.value = ''; });

    return async function openSettings(refresh) {
        saved = await api('/api/settings/model');
        refresh(saved);
        provider.replaceChildren(...Object.entries(saved.providers).map(([id, spec]) => new Option(spec.label, id)));
        provider.value = saved.provider;
        preview();
        dialog.showModal();
    };
}
