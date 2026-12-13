const TIMEOUT = 4000;

async function probe(url, get) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT);
  try {
    const res = await get(url, {
      method: 'GET',
      cache: 'no-store',
      redirect: 'manual',
      credentials: 'omit',
      signal: ctrl.signal,
      headers: { Accept: 'application/json' },
    });
    try {
      const data = await res.json();
      // A valid JSON null is not a health report. Keep this failure local.
      if (!data || typeof data !== 'object' || Array.isArray(data)) return { res, data: undefined };
      return { res, data };
    } catch (err) {
      if (ctrl.signal.aborted) throw err;
      return { res, data: undefined };
    }
  } catch (err) {
    return { error: ctrl.signal.aborted || err?.name === 'AbortError' ? 'timeout' : 'error' };
  } finally {
    clearTimeout(timer);
  }
}

async function checkWorkbench(get) {
  const r = await probe('/api/health', get);
  if (r.error) return { name: '工作台', ok: false, detail: r.error === 'timeout' ? '检查超时' : '无法连接' };
  if (!r.res || r.res.status !== 200) return { name: '工作台', ok: false, detail: '服务异常' };
  if (r.data === undefined) return { name: '工作台', ok: false, detail: '响应格式异常' };
  const ok = r.data.status === 'ok' && r.data.mode === 'simulation';
  return { name: '工作台', ok, detail: ok ? '模拟模式' : '状态不符' };
}

async function checkAgent(get) {
  const r = await probe('/agent/api/health', get);
  if (r.error) return { name: 'Agent', ok: false, detail: r.error === 'timeout' ? '检查超时' : '无法连接' };
  if (!r.res || r.res.status !== 200) return { name: 'Agent', ok: false, detail: '服务异常' };
  if (r.data === undefined) return { name: 'Agent', ok: false, detail: '响应格式异常' };
  const ok = r.data.status === 'ok';
  return { name: 'Agent', ok, detail: ok ? '仅服务可达' : '状态不符' };
}

async function checkEngine(get) {
  const r = await probe('/api/engine/access', get);
  if (r.error) return { name: '云模式', ok: false, detail: r.error === 'timeout' ? '检查超时' : '无法连接' };
  if (!r.res || r.res.status !== 200) return { name: '云模式', ok: false, detail: '服务异常' };
  if (r.data === undefined) return { name: '云模式', ok: false, detail: '响应格式异常' };
  const ok = r.data.cloud === true;
  return { name: '云模式', ok, detail: ok ? '仅已配置' : '未配置' };
}

export async function checkServices(get = fetch) {
  return Promise.all([
    checkWorkbench(get),
    checkAgent(get),
    checkEngine(get),
  ]);
}
