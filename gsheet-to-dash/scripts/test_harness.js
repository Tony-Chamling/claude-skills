/**
 * test_harness.js — the harness must not hand out false PASSes.
 *   node test_harness.js
 * Each check pins a behaviour where a forgiving mock once hid (or would hide)
 * a real Apps Script failure. Found in tester rounds 1-3, 2026-11-21.
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const assert = require('assert');
const H = require('./gas_harness');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'harness-test-'));
const gs = src => { const p = path.join(dir, 'h' + Math.random().toString(36).slice(2) + '.gs'); fs.writeFileSync(p, src); return p; };
const R = H.runner('gas_harness.js - must fail where real Apps Script fails');

R.check('X1', 'Cache holds values: a write path that forgets cache.remove serves STALE data', () => {
  const c = H.loadGs([gs(`
    var C = CacheService.getScriptCache();
    function list_() { var v = C.get('k'); if (v) return JSON.parse(v); var x = [1,2,3]; C.put('k', JSON.stringify(x)); return x; }
    function remove3_() { /* forgot C.remove('k') */ }
  `)], {});
  c.list_(); c.remove3_();
  assert.strictEqual(JSON.stringify(c.list_()), '[1,2,3]', 'stale value should still be served');
});
R.check('X2', 'Cache rejects a value over 100 KB (e.g. caching 12k rows as JSON)', () => {
  const c = H.loadGs([gs('function big_() { CacheService.getScriptCache().put("k", new Array(110 * 1024).join("x")); }')], {});
  assert.throws(() => c.big_(), /too large/);
});
R.check('X3', 'User cache is per user; script cache is shared', () => {
  const src = gs('function put_(v) { CacheService.getUserCache().put("u", v); CacheService.getScriptCache().put("s", v); }\n' +
                 'function get_() { return [CacheService.getUserCache().get("u"), CacheService.getScriptCache().get("s")]; }');
  const a = H.loadGs([src], { email: 'a@example.com' });
  a.put_('A');
  assert.strictEqual(JSON.stringify(Array.from(a.get_())), '["A","A"]');
});
R.check('X4', 'Properties hold values and reject > 9 KB', () => {
  const c = H.loadGs([gs('var P = PropertiesService.getScriptProperties();\nfunction set_(v) { P.setProperty("k", v); return P.getProperty("k"); }')], {});
  assert.strictEqual(c.set_('1'), '1');
  assert.throws(() => c.set_(new Array(10 * 1024).join('x')), /too large/);
});
R.check('X5', 'formatDate: common patterns correct', () => {
  const D = new Date(2026, 10, 21, 0, 5, 9);
  assert.strictEqual(H.formatDate(D, 'Asia/Kolkata', 'yyyy-MM-dd'), '2026-11-21');
  assert.strictEqual(H.formatDate(D, 'Asia/Kolkata', 'dd MMM yyyy, HH:mm'), '21 Nov 2026, 00:05');
  assert.strictEqual(H.formatDate(D, 'Asia/Kolkata', 'd/M/yy h:mm a'), '21/11/26 12:05 AM');
  assert.strictEqual(H.formatDate(D, 'Asia/Kolkata', "yyyy-MM-dd'T'HH:mm:ss"), '2026-11-21T00:05:09');
  assert.strictEqual(H.formatDate(D, 'Asia/Kolkata', 'EEE'), 'Sat');
});
R.check('X6', 'formatDate: unimplemented runs THROW instead of mis-formatting (MMMM, ddd, EEEE, Z)', () => {
  const D = new Date(2026, 10, 21);
  ['MMMM', 'ddd', 'EEEE', 'Z', 'yyy'].forEach(p =>
    assert.throws(() => H.formatDate(D, 'Asia/Kolkata', p), /not implemented/, p));
});
R.check('X7', 'A1 notation addresses the right cells (B2:D3, d3:b2, AA10)', () => {
  const sh = H.makeSheet('T', [['a', 'b', 'c', 'd'], ['e', 'f', 'g', 'h'], ['i', 'j', 'k', 'l']]);
  assert.strictEqual(JSON.stringify(sh.getRange('B2:D3').getValues()), '[["f","g","h"],["j","k","l"]]');
  assert.strictEqual(JSON.stringify(sh.getRange('d3:b2').getValues()), '[["f","g","h"],["j","k","l"]]');
  const r = sh.getRange('AA10');
  assert.deepStrictEqual([r.getRow(), r.getColumn()], [10, 27]);
});
R.check('X8', 'Shape mismatch, zero-row range and missing lock timeout all throw', () => {
  const sh = H.makeSheet('T', [['a', 'b'], ['c', 'd']]);
  assert.throws(() => sh.getRange(1, 1, 2, 2).setValues([[1, 2, 3]]), /does not match/);
  assert.throws(() => sh.getRange(1, 1, 0, 3), /at least 1/);
  const c = H.loadGs([gs('function lk_() { LockService.getScriptLock().waitLock(); }')], {});
  assert.throws(() => c.lk_(), /timeout is required/);
});
R.check('X9', 'toClient: Date and function throw; undefined becomes null or is dropped', () => {
  assert.throws(() => H.toClient({ a: new Date() }), /Date/);
  assert.throws(() => H.toClient([function () {}]), /function/);
  assert.strictEqual(JSON.stringify(H.toClient([1, undefined, { x: undefined, y: 2 }])), '[1,null,{"y":2}]');
  assert.strictEqual(H.toClient(undefined), null);
});

R.summary();
fs.rmSync(dir, { recursive: true, force: true });
