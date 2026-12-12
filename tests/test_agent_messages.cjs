const assert = require('node:assert/strict');

(async () => {
  const {renderMessage} = await import('../src/ai4s_demo/web/message.js');
  assert.equal(renderMessage('```python\nprint("<test>")\n```'),
    '<pre><code>print(&quot;&lt;test&gt;&quot;)</code></pre>');
  const unsafe = renderMessage('<img src=x onerror=alert(1)>\n\n**<script>alert(1)</script>**\n\n[x](javascript:alert(1))');
  assert.ok(unsafe.includes('&lt;img'));
  assert.ok(unsafe.includes('&lt;script&gt;'));
  assert.ok(!/<(?:img|script|a)\b/.test(unsafe));
  console.log('PASS code block escaping and rejection of executable HTML and links');
})().catch(error => { console.error(error); process.exitCode = 1; });
