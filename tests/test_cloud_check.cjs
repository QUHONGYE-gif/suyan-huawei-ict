const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { resolve } = require('node:path');
const modulePath = process.argv[2] || resolve(__dirname, '../web/demo/cloud-check.js');
const checks = import('data:text/javascript;base64,' + readFileSync(modulePath).toString('base64'));

const responses = {
  '/api/health': {status: 'ok', mode: 'simulation'},
  '/agent/api/health': {status: 'ok', agent: {private: 'test-marker'}},
  '/api/engine/access': {cloud: true},
};

test('three credential-free, concurrent GETs return only public status labels', async () => {
  const { checkServices } = await checks;
  const seen = [];
  const promise = checkServices(async (path, options) => {
    seen.push(path);
    assert.equal(options.method, 'GET');
    assert.equal(options.credentials, 'omit');
    assert.equal(options.cache, 'no-store');
    assert.notEqual(options.redirect, 'follow');
    assert.ok(options.signal instanceof AbortSignal);
    return Response.json(responses[path]);
  });
  assert.deepEqual(seen, Object.keys(responses));
  const rows = await promise;
  assert.deepEqual(rows.map(row => row.name), ['工作台', 'Agent', '云模式']);
  assert.ok(rows.every(row => row.ok));
  assert.doesNotMatch(JSON.stringify(rows), /test-marker/);
});

test('a JSON null from one service leaves the two other checks available', async () => {
  const { checkServices } = await checks;
  const rows = await checkServices(path => Response.json(path === '/agent/api/health' ? null : responses[path]));
  assert.deepEqual(rows.map(row => row.ok), [true, false, true]);
});

test('invalid mode, HTTP failure, malformed response and string booleans fail closed', async () => {
  const { checkServices } = await checks;
  const rows = await checkServices(path => {
    if (path === '/api/health') return Response.json({status: 'ok', mode: 'unknown'});
    if (path === '/agent/api/health') return Response.json({status: 'ok'}, {status: 503});
    return Response.json({cloud: 'true'});
  });
  assert.deepEqual(rows.map(row => row.ok), [false, false, false]);
  const errors = await checkServices(path => {
    if (path === '/agent/api/health') throw new Error('test-marker');
    if (path === '/api/health') throw new DOMException('test-marker', 'AbortError');
    return new Response('test-marker');
  });
  assert.deepEqual(errors.map(row => row.ok), [false, false, false]);
  assert.doesNotMatch(JSON.stringify(errors), /test-marker/);
});
