/**
 * test_audit.js — keeps audit_public_surface.js honest.
 *   node test_audit.js
 * The API SKILL.md prescribes must PASS; every known way to dodge the audit
 * must FAIL. Each bypass case below was found by the tester on 2026-11-21.
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');
const assert = require('assert');
const H = require('./gas_harness');

const AUDIT = path.join(__dirname, 'audit_public_surface.js');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'audit-test-'));
const write = (name, src) => { const p = path.join(dir, name); fs.writeFileSync(p, src); return p; };
const run = (files, allow) => {
  const args = [AUDIT].concat(files);
  if (allow) args.push('--allow', allow);
  const r = spawnSync(process.execPath, args, { encoding: 'utf8' });
  return { code: r.status, out: r.stdout + r.stderr };
};
const levelOf = (out, name) => {
  const m = new RegExp('^\\s+(\\S+)\\s+\\S+\\s+' + name.replace(/[$]/g, '\\$') + '\\(', 'm').exec(out);
  return m ? m[1] : 'MISSING';
};

const GOOD = `
var CONFIG = Object.freeze({ SHEET_ID: 'x' });
function doGet() { return null; }
function getMyTasks() { return getMyTasks_(me_()); }
function markDone(targets) { return markDone_(targets, me_()); }
function markException(targets, reason) { return markException_(targets, reason, me_()); }
function undoDone(targets) { return undoDone_(targets, me_()); }
function checkSetup() { return { ok: true }; }
function me_() { return String(Session.getActiveUser().getEmail() || '').toLowerCase(); }
function getMyTasks_(email) {}
function markDone_(targets, email) {}
function markException_(targets, reason, email) {}
function undoDone_(targets, email) {}
`;
const GOOD_ALLOW = 'doGet,getMyTasks,markDone,markException,undoDone,checkSetup';

const R = H.runner('audit_public_surface.js - the gate must be passable, and must not be dodgeable');

R.check('A1', 'The API SKILL.md prescribes passes with its --allow list (exit 0)', () => {
  const r = run([write('good.gs', GOOD)], GOOD_ALLOW);
  assert.strictEqual(r.code, 0, r.out);
  assert.strictEqual(levelOf(r.out, 'markDone'), 'ok', r.out);
});

R.check('A2', 'Same file without --allow fails: undeclared surface', () => {
  const r = run([write('good2.gs', GOOD)]);
  assert.strictEqual(r.code, 1, r.out);
  assert.strictEqual(levelOf(r.out, 'getMyTasks'), 'UNDECL');
});

const BYPASS = [
  ['B1', 'indented top-level declaration', '  function f1(emailOverride) {}', 'f1', 'HIGH'],
  ['B2', 'async function', 'async function f2(email) {}', 'f2', 'HIGH'],
  ['B3', 'BOM before the first function', '﻿function f3(email) {}', 'f3', 'HIGH'],
  ['B4', 'default param containing parentheses', 'function f4(a = Math.max(1,2), email) {}', 'f4', 'HIGH'],
  ['B5', 'reads arguments with no declared params', 'function f5() { var who = arguments[0]; }', 'f5', 'UNDECL'],
  ['B6', 'this.x = function', 'this.f6 = function (sheetId) {};', 'f6', 'HIGH'],
  ['B7', 'var x = function', 'var f7 = function (tab) {};', 'f7', 'HIGH'],
  ['B8', 'top-level const arrow function', 'const f8 = (email) => email;', 'f8', 'UNDECL'],
  ['B9', 'identity param named "who"', 'function f9(rows, who) {}', 'f9', 'HIGH'],
  ['B10', 'identity param named "as"', 'function f10(rows, as) {}', 'f10', 'HIGH'],
  ['B11', 'one-letter param, not declared', 'function f11(e) {}', 'f11', 'UNDECL'],
  ['B12', 'onEdit entry point, not declared', 'function onEdit(e) {}', 'onEdit', 'UNDECL'],
  ['B13', 'same-line declarations', 'function a13() {} function f13(userEmail) {}', 'f13', 'HIGH'],
  ['B14', 'destructured identity param', 'function f14({ email }) {}', 'f14', 'HIGH']
];
BYPASS.forEach(([id, what, src, name, want]) => {
  R.check(id, what + ' -> ' + want + ', exit != 0', () => {
    const r = run([write(id + '.gs', 'function doGet() {}\n' + src + '\n')], 'doGet');
    assert.notStrictEqual(r.code, 0, 'exit 0:\n' + r.out);
    assert.strictEqual(levelOf(r.out, name), want, r.out);
  });
});

R.check('A3', 'HIGH cannot be cleared by putting it in --allow', () => {
  const r = run([write('hi.gs', 'function doGet() {}\nfunction markDone(rows, emailOverride) {}\n')], 'doGet,markDone');
  assert.strictEqual(r.code, 1, r.out);
  assert.strictEqual(levelOf(r.out, 'markDone'), 'HIGH');
});

R.check('A4', 'An HTML file alone is skipped and the run FAILS (nothing audited)', () => {
  const r = run([write('App.html', '<script>function x(email){}</script>')]);
  assert.strictEqual(r.code, 2, r.out);
});

R.check('A5', 'A file that will not load FAILS instead of passing empty', () => {
  const r = run([write('broken.gs', 'function doGet() {}\nthis is not javascript\n')], 'doGet');
  assert.strictEqual(r.code, 2, r.out);
});

// Round 2 (2026-11-21): files share one scope, in order - like Apps Script.
R.check('D1', 'Same function in two files -> DUP, exit 1 (the stale-copy failure)', () => {
  const a = write('d1a.gs', 'function doGet() {}\nfunction markDone(targets) { return "NEW"; }\n');
  const b = write('d1b.gs', 'function markDone(targets) { return "STALE"; }\n');
  const r = run([a, b], 'doGet,markDone');
  assert.strictEqual(r.code, 1, r.out);
  assert.ok(/DUP\s+d1b\.gs\s+markDone/.test(r.out), r.out);
});
R.check('D2', 'A private helper defined twice is also DUP', () => {
  const a = write('d2a.gs', 'function doGet() {}\nfunction writeRows_() { return 1; }\n');
  const b = write('d2b.gs', 'function writeRows_() { return 2; }\n');
  assert.strictEqual(run([a, b], 'doGet').code, 1);
});
// Round 3 (2026-11-21)
R.check('D4', 'Python-style __name is PUBLIC in Apps Script -> listed (HIGH here), exit 1', () => {
  const r = run([write('d4.gs', "function doGet() {}\nfunction __wipeAll(sheetId) {}\n")], 'doGet');
  assert.strictEqual(r.code, 1, r.out);
  assert.strictEqual(levelOf(r.out, '__wipeAll'), 'HIGH', r.out);
});
R.check('D5', 'Same function declared twice in ONE file -> DUP, exit 1', () => {
  const r = run([write('d5.gs', "function doGet() {}\nfunction helper_() { return 'old'; }\nfunction helper_() { return 'new'; }\n")], 'doGet');
  assert.strictEqual(r.code, 1, r.out);
  assert.ok(/DUP\s+d5\.gs\s+helper_/.test(r.out), r.out);
});
R.check('D3', 'Infinite top-level loop is cut off -> exit 2, not a hang', () => {
  const r = run([write('loop.gs', 'function doGet() {}\nwhile (true) {}\n')], 'doGet');
  assert.strictEqual(r.code, 2, r.out);
});

// HARMLESS - legitimate shapes that must still PASS, so the gate never cries wolf.
const HARMLESS = [
  ['H1', 'project split across files, CONFIG in the first', [
    ['h1cfg.gs', "const CONFIG = Object.freeze({ ID: 'x', TAB: 'Master' });\n"],
    ['h1main.gs', 'const SS_ID = CONFIG.ID;\n' + GOOD.replace("var CONFIG = Object.freeze({ SHEET_ID: 'x' });", '')]
  ]],
  ['H2', 'top-level sheet handle (legal, if slow)', [
    ['h2.gs', "var SH = SpreadsheetApp.openById('x').getSheetByName('Master');\nvar N = SH.getLastRow();\n" + GOOD]
  ]],
  ['H3', 'Windows line endings', [['h3.gs', GOOD.replace(/\n/g, '\r\n')]]],
  ['H4', 'comments and JSDoc mentioning risky names', [
    ['h4.gs', '/** markDone(rows, emailOverride) used to exist - removed. */\n// function old(email) {}\n' + GOOD]
  ]],
  ['H5', 'user cache, document lock, A1 ranges, UUIDs at top level', [
    ['h5.gs', "var C1 = CacheService.getUserCache(); var L1 = LockService.getDocumentLock();\n" +
              "var R1 = SpreadsheetApp.openById('x').getSheetByName('T').getRange('A1:C3').getNumRows();\n" +
              'var U1 = Utilities.getUuid();\n' + GOOD]
  ]]
];
HARMLESS.forEach(([id, what, fileList]) => {
  R.check(id, 'harmless: ' + what + ' -> PASS', () => {
    const r = run(fileList.map(([n, s]) => write(n, s)), GOOD_ALLOW);
    assert.strictEqual(r.code, 0, r.out);
  });
});

R.check('A6', 'Reference Code.gs: the 6 known HIGHs are still reported', () => {
  const ref = path.join(__dirname, '..', 'assets', 'reference', 'Code.gs');
  const r = run([ref], 'doGet,getMyTasks,markDone,markException,undoDone,computeScores,writeMisFeed,checkSetup,installTriggers,include');
  assert.strictEqual(r.code, 1, r.out);
  ['getMyTasks', 'markDone', 'markException', 'undoDone', 'computeScores', 'writeMisFeed']
    .forEach(n => assert.strictEqual(levelOf(r.out, n), 'HIGH', n + '\n' + r.out));
});

R.summary();
fs.rmSync(dir, { recursive: true, force: true });
