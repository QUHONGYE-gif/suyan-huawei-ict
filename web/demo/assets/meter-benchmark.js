// The immutable ECS recording is also in the offline competition evidence bundle.
const snapshot = new URL('./meter-20261213.json', import.meta.url);
const integrity = 'sha256-g61XNkKccUtdhUw6L1yLg0PEG5Y2ZBiW0JdRkusfaQc=';
const groups = [
  ['相同请求', ['replay']],
  ['更改排名数量', ['rerank']],
  ['重算条件', ['new_input', 'new_version', 'force']],
];
const conditions = {
  replay: '输入、版本和排名数量均未变化。读取已核验的汇总，再取前 5 名。',
  rerank: '从前 5 名改为前 10 名。电表总量不受影响，只需重新排名。',
  new_input: '首条读数已修改，输入摘要不同，需要重新汇总。',
  new_version: '版本标识从 v1 改为 v2，计算公式未变。版本不匹配，旧汇总不可用。',
  force: '请求明确要求重算，因此跳过 RDS 查询，直接处理原始读数。',
};
const labels = {new_input: '输入变化', new_version: '版本变化', force: '强制重算'};
const ms = n => n.toFixed(1);
const count = n => n.toLocaleString('en-US');
const sumTime = (rows, arm) => rows.reduce((total, r) => total + r[arm].wall_ms, 0);
const hit = row => row.policy.reason === 'verified_obs';
const faster = row => row.policy.wall_ms < row.full.wall_ms;
const label = row => labels[row.scenario] || '第 ' + row.trial + ' 组';

function chart(rows, scale) {
  return rows.map(({full, policy}, i) => {
    const delta = policy.wall_ms - full.wall_ms;
    return `<button class="meter-row" data-trial="${i}" aria-pressed="false">
      <span>${label(rows[i])}</span>
      <span class="meter-bars" aria-hidden="true">
        <i style="width:${100 * full.wall_ms / scale}%"></i>
        <i style="width:${100 * policy.wall_ms / scale}%"></i>
      </span>
      <span>${ms(full.wall_ms)}</span><span>${ms(policy.wall_ms)}</span>
      <strong class="${delta > 0 ? 'meter-slower' : 'meter-faster'}">${delta > 0 ? '+' : '−'}${ms(Math.abs(delta))}</strong>
    </button>`;
  }).join('');
}

function decision(row, esc) {
  const {policy, full, order} = row;
  const hashes = [
    ['本次输入', policy.input_sha256], ['电表汇总', policy.totals_sha256],
    ['排名结果', policy.top_sha256],
  ];
  return `<div class="meter-line"><h3>${label(row)} · 决策依据</h3>
    <span class="pill ${hit(row) ? 'good' : 'blue'}">${hit(row) ? '复用汇总' : '重新汇总'}</span></div>
    <p>${conditions[row.scenario]}</p>
    <dl>
      <div><dt>实际汇总次数</dt><dd>重算组 ${full.events.length} 次 · 策略组 ${policy.events.length} 次</dd></div>
      <div><dt>执行顺序</dt><dd>${order[0] === 'full' ? '完整重算 → 按策略' : '按策略 → 完整重算'}</dd></div>
      <div><dt>版本标识</dt><dd>${esc(row.version)}</dd></div>
      <div><dt>策略耗时</dt><dd>${policy.wall_ms.toFixed(3)} ms</dd></div>
      <div><dt>汇总来源</dt><dd>${hit(row) ? 'RDS 索引 → OBS 文件' : 'ECS 重新遍历 CSV'}</dd></div>
    </dl>
    ${hit(row) ? `<div class="meter-id">来源编号<code>${esc(policy.source_id)}</code></div>` : ''}
    <details><summary>查看前 ${row.k} 名与 SHA-256</summary>
      <ol>${policy.top.map(([id, wh]) => `<li>${esc(id)} <b>${count(wh)} Wh</b></li>`).join('')}</ol>
      ${hashes.map(([name, hash]) => `<div class="meter-id">${name}<code>${esc(hash)}</code></div>`).join('')}
    </details>`;
}

export async function mount(root, esc) {
  const response = await fetch(snapshot, {integrity});
  if (!response.ok) throw new Error('Missing benchmark data');
  const {pairs, meters, intervals, publish, seed, source_id, started} = await response.json();
  if (!root.isConnected) return;
  const hits = pairs.filter(hit);
  const baseline = sumTime(pairs, 'full');
  const policyTime = sumTime(pairs, 'policy');
  const stats = [
    ['配对结果一致', pairs.filter(r => r.ok).length, pairs.length, '组'],
    ['跳过重复汇总', hits.length, pairs.length, '次'],
    ['复用后更快', hits.filter(faster).length, hits.length, '次'],
    ['按要求重新汇总', pairs.filter(r => !hit(r) && r.policy.events.length === 1).length, pairs.length - hits.length, '次'],
  ];
  // Use one zero-based scale across all tabs, including slow reads.
  const scale = Math.ceil(Math.max(...pairs.flatMap(r => [r.full.wall_ms, r.policy.wall_ms])) / 10) * 10;
  root.innerHTML = `
    <div class="page-heading"><div>
      <h1>复用实测 <span class="pill blue">华为云 ECS · 只读</span></h1>
      <p>${esc(started.slice(0, 10))} · ${meters} 个合成电表，${count(meters * intervals)} 条读数。独立脚本实测，未运行科研模型。</p>
    </div><a class="btn" href="${esc(snapshot.href)}" download>下载原始记录 <svg class="icon"><use href="#i-download"/></svg></a></div>
    <div class="meter-stats panel">${stats.map(([name, n, total, unit]) =>
      `<div><span>${name}</span><b>${n}</b> / ${total} ${unit}</div>`).join('')}</div>
    <section class="panel">
      <div class="meter-tabs" role="group" aria-label="对照场景">
        ${groups.map(([name],i) => `<button data-scenario="${i}">${name}</button>`).join('')}
      </div>
      <div class="meter-grid">
        <div class="meter-graph">
          <div class="meter-line"><h2>单次请求耗时</h2><span>单位 ms · 正值表示按策略更慢 · 点击各组查看依据</span></div>
          <div class="meter-row meter-columns"><span>条件</span><span>0 – ${scale} ms</span>
            <span>完整重算</span><span>按策略</span><span>耗时差</span></div>
          <div class="meter-rows"></div>
          <p class="meter-note" role="status"></p>
        </div>
        <aside class="meter-decision" aria-label="选中记录详情" aria-live="polite"></aside>
      </div>
    </section>
    <section class="panel meter-cost">
      <h2>计入首次归档后，${pairs.length} 次请求共少用 ${ms(baseline - policyTime - publish.wall_ms)} ms</h2>
      <p>完整重算共 ${ms(baseline)} ms。策略组请求合计 ${ms(policyTime)} ms，另计首次汇总与归档 ${ms(publish.wall_ms)} ms，共 ${ms(policyTime + publish.wall_ms)} ms。</p>
      <details><summary>测量口径与归档来源</summary>
        <p>随机种子 ${seed}，每个电表 ${count(intervals)} 次读数。两组均计算输入摘要并排名，策略组计入实际发生的 RDS 查询和 OBS 读取校验。配对交替执行，不含输入生成和进程启动时间。</p>
        <p>Redis 仅缓存运行进度。汇总文件由 OBS 保存，首次归档后独立回读，结果另经 SQLite 核对。数据来自同一台 ECS 上的单份合成样本，不能用于推算科研任务或云账单节省。</p>
        <div class="meter-id">归档编号<code>${esc(source_id)}</code></div>
        <div class="meter-id">OBS 文件 · ${count(publish.receipt.bytes)} 字节 · SHA-256<code>${esc(publish.receipt.sha256)}</code></div>
      </details>
    </section>`;

  const tabs = root.querySelectorAll('[data-scenario]');
  const chartBody = root.querySelector('.meter-rows');
  function selectGroup(index) {
    tabs.forEach((tab,i) => tab.setAttribute('aria-pressed', String(index === i)));
    const rows = pairs.filter(row => groups[index][1].includes(row.scenario));
    chartBody.innerHTML = chart(rows, scale);
    const buttons = chartBody.querySelectorAll('[data-trial]');
    function selectRow(selected) {
      buttons.forEach((button,i) => button.setAttribute('aria-pressed', String(i === selected)));
      root.querySelector('.meter-decision').innerHTML = decision(rows[selected], esc);
    }
    buttons.forEach((button,i) => button.onclick = () => selectRow(i));
    selectRow(0);
    const diff = sumTime(rows, 'policy') - sumTime(rows, 'full');
    const slower = rows.filter(r => r.policy.wall_ms > r.full.wall_ms).length;
    const comparison = slower ? `${slower} 组比重算更慢` : '每组均比重算更快';
    root.querySelector('.meter-note').textContent = index === 2
      ? '三个条件各测一次，均按要求重算。额外校验也会产生耗时。'
      : `${rows.length} 组均复用了汇总，${comparison}。合计${diff < 0 ? '少' : '多'}用 ${ms(Math.abs(diff))} ms。`;
  }
  tabs.forEach((button,i) => button.onclick = () => selectGroup(i));
  selectGroup(0);
}
