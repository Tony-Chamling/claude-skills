/**
 * smoke_reference.js — proves two things at once:
 *   (a) gas_harness.js works, and
 *   (b) the reference Code.gs's guards actually say NO.
 *
 *   node smoke_reference.js              # all checks must PASS
 *   node smoke_reference.js --negative   # each guard removed in turn: its check must FAIL
 *
 * Synthetic data only (no real VKSG rows). Every expected number below was
 * worked out BY HAND from the rows in build(), not read back from the code.
 * Clock pinned to Monday 2026-09-07 09:30 local.
 */
'use strict';
const path = require('path');
const assert = require('assert');
const H = require('./gas_harness');

const CODE = path.join(__dirname, '..', 'assets', 'reference', 'Code.gs');
const NOW = [2026, 8, 7, 9, 30];

// Master: DOER, EMAIL, DEPT, TASKID, FREQ, TASK, PLANNED, ACTUAL, STATUS
function build(D) {
  return {
    'Doer List': [
      ['Name', 'Department', 'Email'],
      ['Asha', 'Accounts', 'asha@example.com'],
      ['Ravi Legal', 'Legal', 'ravi@example.com']          // Master still says "Rav Legal"
    ],
    Master: [
      ['Owner', 'Email', 'Dept', 'Task ID', 'Freq', 'Task', 'Planned', 'Actual', 'Status'],
      ['Asha', 'asha@example.com', 'Accounts', 'T1', 'D', 'Bank recon',         new D(2026, 8, 7), '', ''],      // r2 today
      ['Asha', 'asha@example.com', 'Accounts', 'T2', 'W', 'GST check',          new D(2026, 8, 7), '', ''],      // r3 today
      ['Asha', 'asha@example.com', 'Accounts', 'T3', 'M', 'Vendor ledger',      new D(2026, 8, 3), '', ''],      // r4 overdue
      ['Asha', 'asha@example.com', 'Accounts', 'T4', 'D', 'Tomorrow task',      new D(2026, 8, 8), '', ''],      // r5 future
      ['Rav Legal', 'ravi@example.com', 'Legal', 'T5', 'D', 'File notice',      new D(2026, 8, 7), '', ''],      // r6 other doer
      ['Asha', 'asha@example.com', 'Accounts', 'T6', 'D', 'Done earlier today', new D(2026, 8, 7), new D(2026, 8, 7, 8, 0), 'Done'],   // r7
      ['Asha', 'asha@example.com', 'Accounts', 'T7', 'W', 'Mon same-day',       new D(2026, 7, 31), new D(2026, 7, 31, 18, 34), 'Done'], // r8 on time
      ['Asha', 'asha@example.com', 'Accounts', 'T8', 'W', 'Tue done Thu',       new D(2026, 8, 1), new D(2026, 8, 3, 11, 0), 'Done']    // r9 late
    ]
  };
}

function ctxFor(extra, transform) {
  return H.loadGs([CODE], Object.assign({
    now: NOW, email: 'asha@example.com', sheets: build, transform
  }, extra || {}));
}

// Each check: id, description, body(transform). Mutations map to the id they must break.
const CHECKS = [
  ['S1', 'Unknown email is refused (not_a_doer)', t => {
    const r = ctxFor({ email: 'stranger@example.com' }, t).getMyTasks();
    assert.strictEqual(r.ok, false); assert.strictEqual(r.error, 'not_a_doer');
  }],
  ['S2', 'Own rows only: today 2, overdue 1, done today 1, future hidden', t => {
    const r = ctxFor({}, t).getMyTasks();
    assert.strictEqual(r.ok, true, JSON.stringify(r));
    assert.deepStrictEqual([r.counts.today, r.counts.overdue, r.counts.doneToday], [2, 1, 1]);
    // Array.from: arrays built inside the vm have the vm's Array prototype, so
    // deepStrictEqual against a Node array fails on identical contents.
    const ids = Array.from(r.routine.concat(r.scheduled, r.overdue).map(i => i.taskId)).sort();
    assert.deepStrictEqual(ids, ['T1', 'T2', 'T3']);
  }],
  ['S3', 'Join by EMAIL survives name drift (Ravi Legal vs Rav Legal)', t => {
    const r = ctxFor({ email: 'ravi@example.com' }, t).getMyTasks();
    assert.strictEqual(r.ok, true); assert.strictEqual(r.counts.today, 1);
  }],
  ['S4', 'markDone stamps Actual AND Status AND log, with no onEdit help', t => {
    const c = ctxFor({}, t);
    const res = c.markDone([{ row: 2, taskId: 'T1' }]);
    assert.strictEqual(res.stamped, 1, JSON.stringify(res));
    const row = c.__sheets.Master.data[1];
    assert.ok(row[7] instanceof c.__Date, 'Actual not a Date'); assert.strictEqual(row[8], 'Done');
    assert.strictEqual(c.__sheets['App Log'].data.length, 2, 'log header + 1 row');
  }],
  ['S5', 'Shifted row (row/TaskID mismatch) is refused, nothing written', t => {
    const c = ctxFor({}, t);
    const res = c.markDone([{ row: 2, taskId: 'T2' }]);
    assert.strictEqual(res.stamped, 0); assert.strictEqual(c.__sheets.Master.data[1][7], '');
  }],
  ['S6', 'Future-dated task cannot be completed early', t => {
    const c = ctxFor({}, t);
    assert.strictEqual(c.markDone([{ row: 5, taskId: 'T4' }]).stamped, 0);
  }],
  ['S7', "Another doer's row cannot be marked", t => {
    const c = ctxFor({}, t);
    assert.strictEqual(c.markDone([{ row: 6, taskId: 'T5' }]).stamped, 0);
    assert.strictEqual(c.__sheets.Master.data[5][7], '');
  }],
  ['S8', 'Lock refused => busy, and writes NOTHING', t => {
    const c = ctxFor({ lockOkFor: 0 }, t);
    const res = c.markDone([{ row: 2, taskId: 'T1' }]);
    assert.strictEqual(res.error, 'busy', JSON.stringify(res));
    assert.strictEqual(c.__sheets.Master.data[1][7], '');
  }],
  ['S9', 'Lock released after a successful write', t => {
    const c = ctxFor({ lockOkFor: 5 }, t);
    c.markDone([{ row: 2, taskId: 'T1' }]);
    assert.strictEqual(c.__released, 1);
  }],
  ['S10', 'Exception logs a reason and leaves Actual EMPTY (blocked != done)', t => {
    const c = ctxFor({}, t);
    const res = c.markException([{ row: 2, taskId: 'T1' }], '-no key from PC');
    assert.strictEqual(res.logged, 1, JSON.stringify(res));
    assert.strictEqual(c.__sheets.Master.data[1][7], '');
    assert.strictEqual(c.__sheets.Master.data[1][8], 'Not done');
  }],
  ['S11', 'Typed text starting with - = + @ is stored as text, not a formula', t => {
    const c = ctxFor({}, t);
    c.markException([{ row: 2, taskId: 'T1' }], '-no key from PC');
    const log = c.__sheets['App Log'].data;
    assert.strictEqual(log[log.length - 1][7], "'-no key from PC");
  }],
  ['S12', 'Week of 31-Aug: planned 3, done 2, on time 1 (same-day 18:34 counts), 33.33% on time', t => {
    const c = ctxFor({}, t);
    const s = c.scoreWeek_(c.readMaster_(), new c.__Date(2026, 7, 31))
               .filter(x => x.doer === 'Asha')[0];
    assert.ok(s, 'no Asha row');
    assert.deepStrictEqual([s.planned, s.done, s.onTime, s.late, s.open], [3, 2, 1, 1, 1]);
    assert.strictEqual(s.doneRate, 66.67); assert.strictEqual(s.onTimeRate, 33.33);
    assert.strictEqual(s.rag, 'Red');
  }],
  ['S13', 'Read is bounded by real rows, not the inflated getLastRow()', t => {
    const c = ctxFor({ pad: { Master: 5000 } }, t);
    const rows = c.readMaster_();
    assert.strictEqual(rows.length, 8, 'rows=' + rows.length);
    const wide = c.__sheets.Master.reads.filter(r => r.nCols === 9);
    assert.ok(wide.length && wide.every(r => r.nRows === 8), JSON.stringify(wide));
  }],
  ['S14', 'Undo clears a same-day own completion, refuses an older one', t => {
    const c = ctxFor({}, t);
    assert.strictEqual(c.undoDone([{ row: 7, taskId: 'T6' }]).cleared, 1);
    assert.strictEqual(c.undoDone([{ row: 8, taskId: 'T7' }]).cleared, 0);
  }],
  ['S15', 'checkSetup catches a wrong project timezone', t => {
    const c = ctxFor({ tz: 'Etc/UTC' }, t);
    assert.strictEqual(c.checkSetup().ok, false);
  }],
  ['S16', 'Double-tap is a no-op: second markDone stamps nothing, first time kept', t => {
    const c = ctxFor({}, t);
    assert.strictEqual(c.markDone([{ row: 2, taskId: 'T1' }]).stamped, 1);
    const first = c.__sheets.Master.data[1][7];
    const again = c.markDone([{ row: 2, taskId: 'T1' }]);
    assert.strictEqual(again.stamped, 0, JSON.stringify(again));
    assert.strictEqual(c.__sheets.Master.data[1][7], first);
  }],
  ['S17', 'Row parser rejects 2.5, [2], "0x2", "2.0" and accepts "2"', t => {
    const c = ctxFor({}, t);
    [2.5, [2], '0x2', '2.0'].forEach(v =>
      assert.strictEqual(c.parseTarget_({ row: v, taskId: 'T1' }), null, 'accepted ' + JSON.stringify(v)));
    assert.strictEqual(c.parseTarget_({ row: '2', taskId: 'T1' }).row, 2);
  }],
  ['S18', 'Everything returned to the page survives google.script.run (no Dates)', t => {
    const c = ctxFor({}, t);
    H.toClient(c.getMyTasks(), 'getMyTasks');
    H.toClient(c.markDone([{ row: 2, taskId: 'T1' }]), 'markDone');
    H.toClient(c.undoDone([{ row: 2, taskId: 'T1' }]), 'undoDone');
  }]
];

// Known defects of the reference (see assets/reference/README.md). Each check
// asserts the CORRECT behaviour, so on the unfixed reference it must FAIL.
// `--known` reports them as REPRODUCED; once fixed they stop reproducing.
const KNOWN = [
  ['K1', 'A time trigger passes an event object; computeScores must not wipe the Scores tab', () => {
    const c = ctxFor({});
    c.computeScores();                                     // a good run first: real score rows
    const good = c.__sheets['Scores Computed'].data.length;
    c.computeScores({ triggerUid: '123', authMode: 'FULL' });
    const after = c.__sheets['Scores Computed'].data.length;
    assert.ok(after >= good, 'scores went from ' + good + ' rows to ' + after);
  }],
  ['K2', 'A reported task still shows as reported after a reload', () => {
    const c = ctxFor({});
    c.markException([{ row: 2, taskId: 'T1' }], 'no key');
    const r = c.getMyTasks();
    const it = r.routine.concat(r.scheduled, r.overdue).filter(i => i.taskId === 'T1')[0];
    assert.ok(it && (it.status === 'Not done' || it.blocked), 'reload returned ' + JSON.stringify(it));
  }],
  ['K3', 'A doer cannot act as another doer by passing an email from the browser', () => {
    const c = ctxFor({});                                  // signed in as Asha
    c.markDone([{ row: 6, taskId: 'T5' }], 'ravi@example.com');
    assert.strictEqual(c.__sheets.Master.data[5][7], '', "Asha marked Ravi's task done");
  }]
];

// Negative controls: remove one guard, the named check must go red.
const MUTATIONS = [
  ['S5',  'Task-ID re-check removed',
    s => s.split("if (String(cur[C.TASKID]).trim() !== t.taskId) { rejected.push(rowNum); continue; }").join('')],
  ['S6',  'future-date gate removed', s => s.replace('|| dayStart_(pl) > today', '')],
  ['S7',  'ownership check removed',
    s => s.split("if (String(cur[C.EMAIL]).trim().toLowerCase() !== doer.email) { rejected.push(rowNum); continue; }").join('')],
  ['S8',  'busy branch swallowed', s => s.replace("return { ok: false, error: 'busy' };", '')],
  ['S9',  'lock never released', s => s.replace('lock.releaseLock();', '')],
  ['S10', 'exception stamps Actual',
    s => s.replace("sh.getRange(rowNum, C.STATUS + 1).setValue('Not done');",
                   "sh.getRange(rowNum, C.ACTUAL + 1, 1, 2).setValues([[now, 'Not done']]);")],
  ['S11', 'formula guard removed', s => s.replace(`return "'" + s;`, 'return s;')],
  ['S12', 'strict > drops Mondays', s => s.replace('if (!(p >= from && p < to)) continue;', 'if (!(p > from && p < to)) continue;')],
  ['S12', 'on-time divides by DONE', s => s.replace('round2_(b.onTime / b.planned * 100)', 'round2_(b.onTime / (b.done || 1) * 100)')],
  ['S12', 'datetime-vs-date comparison', s => s.replace('if (dayStart_(ac) <= p) b.onTime++;', 'if (ac <= p) b.onTime++;')],
  ['S13', 'unbounded getLastRow() read', s => s.replace('var last = lastTaskRow_(sh, reported);', 'var last = reported;')],
  ['S3',  'join by NAME instead of email',
    s => s.replace("if (String(r[C.EMAIL]).trim().toLowerCase() !== doer.email) continue;",
                   "if (String(r[C.DOER]).trim() !== doer.name) continue;")],
  ['S16', '"already done" check removed', s => s.replace('if (cur[C.ACTUAL]) { rejected.push(rowNum); continue; }', '')],
  ['S17', 'hex/decimal string check removed', s => s.replace("if (typeof raw === 'string' && !/^\\d+$/.test(raw.trim())) return null;", '')],
  ['S17', 'non-integer check removed', s => s.replace('row !== Math.floor(row) || ', '')],
  ['S18', 'raw Date returned to the page', s => s.replace('planned: fmtDate_(pl)', 'planned: pl')]
];

const negative = process.argv.includes('--negative');
const known = process.argv.includes('--known');

if (known) {
  console.log('\nKnown defects of the reference - each should REPRODUCE until fixed\n');
  let rep = 0;
  KNOWN.forEach(([id, what, fn]) => {
    try { fn(); console.log('  FIXED?      ' + id + '  ' + what + '  (no longer reproduces - update README)'); }
    catch (e) { rep++; console.log('  REPRODUCED  ' + id + '  ' + what + '\n              ' + String(e.message).split('\n')[0]); }
  });
  console.log('\n' + rep + ' of ' + KNOWN.length + ' reproduced');
  if (rep !== KNOWN.length) process.exitCode = 1;
} else if (!negative) {
  const R = H.runner('Reference Code.gs - guards must hold');
  CHECKS.forEach(([id, what, fn]) => R.check(id, what, () => fn()));
  R.summary();
} else {
  console.log('\nNegative controls - each mutation must turn its check RED\n');
  let ok = 0, bad = 0;
  MUTATIONS.forEach(([target, label, mut]) => {
    let applied = true;
    const transform = src => { const out = mut(src); if (out === src) applied = false; return out; };
    const chk = CHECKS.find(c => c[0] === target);
    let failed = false;
    try { chk[2](transform); } catch (e) { failed = true; }
    if (!applied) { bad++; console.log('  BROKEN   ' + target + '  ' + label + ' - mutation text not found in Code.gs'); }
    else if (failed) { ok++; console.log('  CAUGHT   ' + target + '  ' + label); }
    else { bad++; console.log('  MISSED   ' + target + '  ' + label + ' - check still passes with the guard removed'); }
  });
  console.log('\n' + ok + ' caught, ' + bad + ' missed/broken');
  if (bad) process.exitCode = 1;
}
