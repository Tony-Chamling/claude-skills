/**
 * Client-side oracle checks for App.html.
 *
 *   npm install jsdom      (once)
 *   node test_client.js
 *
 * test_checklist.js covers Code.gs. This covers the SCREEN — every bug in this
 * file's history was found by hand in a browser, which is slow and forgets.
 * Three rounds of review produced three client-side defects (undo batch leaking
 * past its own button, a watchdog that lied about a successful write, and a
 * load() that hung forever); each one is pinned here so it cannot come back.
 *
 * Runs the REAL App.html against the REAL Code.gs. Time is faked, so the 20s
 * watchdog is tested in microseconds instead of a 21-second browser wait.
 */

'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { JSDOM } = require('jsdom');

const HERE = __dirname;
const APP = fs.readFileSync(path.join(HERE, 'App.html'), 'utf8');
const CODE = fs.readFileSync(path.join(HERE, 'Code.gs'), 'utf8');
const RAW = JSON.parse(fs.readFileSync(path.join(HERE, 'fixture_master.json'), 'utf8'));

const FIXED_NOW = new Date(2026, 8, 7, 9, 30, 0).getTime();
const pad2 = n => (n < 10 ? '0' : '') + n;

const DOER_LIST = [
  ['', 'Department', 'Email Address'],
  ['IT Admin', 'IT', 'it.executive@example.com'],
  ['Vivek Agarwal', 'Accounts', 'vivekagarwal@example.com']
];

// ------------------------------------------------------------ fake clock ----

/** Deterministic time. Nothing here ever really waits. */
function installClock(win) {
  let now = 0, seq = 1;
  const timers = new Map();
  win.setTimeout = (fn, ms) => { const id = seq++; timers.set(id, { fn, at: now + (ms || 0) }); return id; };
  win.clearTimeout = id => { timers.delete(id); };
  win.setInterval = () => 0;
  win.clearInterval = () => {};
  return {
    tick(ms) {
      const target = now + (ms || 0);
      for (;;) {
        const due = [...timers.entries()]
          .filter(([, t]) => t.at <= target)
          .sort((a, b) => a[1].at - b[1].at);
        if (!due.length) break;
        const [id, t] = due[0];
        timers.delete(id);
        now = t.at;
        t.fn();
      }
      now = target;
    },
    pending: () => timers.size
  };
}

// ----------------------------------------------------------- GAS mocking ----

function makeSheet(rows) {
  const data = rows.map(r => r.slice());
  const sheet = {
    data,
    getLastRow: () => data.length,
    setFrozenRows: () => sheet,
    clear: () => { data.length = 0; return sheet; },
    getDataRange: () => sheet.getRange(1, 1, data.length, (data[0] || []).length),
    appendRow(r) { data.push(r.slice()); },
    getRange(row, col, nR = 1, nC = 1) {
      return {
        getValues() {
          const out = [];
          for (let i = 0; i < nR; i++) {
            const src = data[row - 1 + i] || [], line = [];
            for (let j = 0; j < nC; j++) {
              const v = src[col - 1 + j];
              line.push(v === undefined ? '' : v);
            }
            out.push(line);
          }
          return out;
        },
        setValues(vals) {
          for (let i = 0; i < vals.length; i++) {
            const r = row - 1 + i;
            if (!data[r]) data[r] = [];
            for (let j = 0; j < vals[i].length; j++) data[r][col - 1 + j] = vals[i][j];
          }
          return this;
        },
        setValue(v) { return this.setValues([[v]]); }
      };
    }
  };
  return sheet;
}

/** One fully wired app: real App.html + real Code.gs + fake time + fake server. */
function boot(opts = {}) {
  const dom = new JSDOM(
    '<!doctype html><html><head></head><body>' + APP + '</body></html>',
    { runScripts: 'outside-only', pretendToBeVisual: false }
  );
  const win = dom.window;
  const clock = installClock(win);

  // Pin the clock the app code sees.
  const RealDate = win.Date;
  function Fake(a, b, c, d, e, f, g) {
    switch (arguments.length) {
      case 0: return new RealDate(FIXED_NOW);
      case 1: return new RealDate(a);
      case 2: return new RealDate(a, b);
      case 3: return new RealDate(a, b, c);
      default: return new RealDate(a, b, c, d, e, f, g);
    }
  }
  Fake.prototype = RealDate.prototype;
  Fake.now = () => FIXED_NOW;
  Fake.parse = RealDate.parse; Fake.UTC = RealDate.UTC;
  win.Date = Fake;

  const revive = row => row.map(v => {
    if (v && typeof v === 'object' && v.__date__) return new RealDate(v.__date__);
    return v === null ? '' : v;
  });
  const master = makeSheet([
    ['Owner', 'Email of Person Accountable', 'Department', 'Task ID', 'Freq',
     'Task', 'Planned', 'Actual', 'Status'],
    ...(opts.master ? opts.master(RealDate) : RAW.map(revive))
  ]);
  const sheets = { 'Master': master, 'Doer List': makeSheet(DOER_LIST) };

  Object.assign(win, {
    Session: {
      getActiveUser: () => ({ getEmail: () => opts.email || 'it.executive@example.com' }),
      getScriptTimeZone: () => 'Asia/Kolkata'
    },
    SpreadsheetApp: { openById: () => ({
      getSheetByName: n => sheets[n] || null,
      insertSheet(n) { sheets[n] = makeSheet([]); return sheets[n]; }
    })},
    LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
    Utilities: { formatDate: d =>
      d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) },
    Logger: { log() {} },
    ScriptApp: { getProjectTriggers: () => [], newTrigger: () => ({}) },
    HtmlService: {}
  });
  win.eval(CODE);                                   // the real server

  // Fake google.script.run. `lag` is in fake-milliseconds; `dead` never replies,
  // which is the failure mode a real dead connection produces.
  const state = { lag: 50, dead: false, calls: [] };
  function api(ok, bad) {
    const a = {};
    ['getMyTasks', 'markDone', 'markException', 'undoDone', 'computeScores']
      .forEach(fn => {
        a[fn] = function () {
          const args = [].slice.call(arguments);
          state.calls.push({ fn, args });
          if (state.dead) return;                   // silence, not an error
          win.setTimeout(() => {
            try { const r = win[fn].apply(null, args); if (ok) ok(r); }
            catch (e) { if (bad) bad(e); }
          }, state.lag);
        };
      });
    a.withSuccessHandler = f => api(f, bad);
    a.withFailureHandler = f => api(ok, f);
    return a;
  }
  win.google = { script: { run: api(null, null) } };

  // Run App.html's own scripts, in order.
  const bodies = [...APP.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  bodies.forEach(b => win.eval(b));
  clock.tick(200);                                  // let the initial load settle

  const $ = id => win.document.getElementById(id);
  return {
    win, clock, sheets, state, $,
    rows: () => win.document.querySelectorAll('.row').length,
    actuals: () => master.data.filter(r => r[7] instanceof RealDate).length,
    toast: () => $('toastMsg').textContent,
    undoShown: () => !$('toastAct').hidden,
    view: () => (!$('vMain').hidden ? 'main' : !$('vErr').hidden ? 'error' : 'loading'),
    tapFirst: () => win.document.querySelectorAll('.row')[0].querySelector('.tick').click(),
    skipFirst: () => win.document.querySelectorAll('.row')[0].querySelector('.skip').click(),
    tapFirstUnblocked: () => [...win.document.querySelectorAll('.row')]
      .filter(r => !r.classList.contains('blocked'))[0].querySelector('.tick').click()
  };
}

// ---------------------------------------------------------------- checks ----

let pass = 0, fail = 0;
function check(id, what, fn) {
  try { fn(); pass++; console.log(`  PASS  ${id}   ${what}`); }
  catch (e) { fail++; console.log(`  FAIL  ${id}   ${what}\n         ${e.message.split('\n')[0]}`); }
}

console.log('\nVKSG Checklist - client oracle checks (App.html in jsdom)\n');

check('C1 ', 'Boots and renders IT Admin\'s 10 tasks in 3 rounds', () => {
  const a = boot();
  assert.strictEqual(a.view(), 'main', 'should be on the list view');
  assert.strictEqual(a.rows(), 10, `rows=${a.rows()}`);
  assert.strictEqual(a.win.document.querySelectorAll('.rhead').length, 3);
});

// Regression: load() had no watchdog. A call that never returned left the app on
// the loading skeleton forever - and the Try again button lives in the hidden
// error view, so there was no way out but a manual reload.
check('C2 ', 'A hung load() ends in a readable error WITH Try again, not a skeleton', () => {
  const a = boot();
  a.state.dead = true;
  a.$('retry').click();                             // its listener is load()
  a.clock.tick(1000);
  assert.strictEqual(a.view(), 'loading', 'should be waiting at this point');

  a.clock.tick(20000);                              // past the watchdog
  assert.strictEqual(a.view(), 'error', 'must give up and show the error view');
  assert.ok(/could not reach the server/i.test(a.$('errBody').textContent),
            `message was: ${a.$('errBody').textContent}`);
  const retry = a.$('retry');
  assert.ok(!a.$('vErr').hidden && a.$('vErr').contains(retry), 'Try again must be reachable');

  // And Try again must actually recover once the server is back.
  a.state.dead = false;
  retry.click();
  a.clock.tick(500);
  assert.strictEqual(a.view(), 'main', 'Try again should recover');
  assert.strictEqual(a.rows(), 10);
});

// Regression: undoBatch outlived its own UNDO button. Complete A, report B (a
// toast with no action, which HIDES undo), complete C - one UNDO reverted A too.
check('C3 ', 'UNDO never reverts a completion whose undo button already vanished', () => {
  const a = boot();
  const start = a.actuals();

  a.tapFirst(); a.clock.tick(500);
  assert.strictEqual(a.actuals(), start + 1, 'A should be done');
  assert.ok(a.undoShown(), 'UNDO should be offered for A');

  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = 'no key from PC';
  a.$('shSave').click(); a.clock.tick(500);
  assert.ok(!a.undoShown(), 'reporting hides UNDO - A now looks final to the doer');

  a.tapFirstUnblocked(); a.clock.tick(500);
  assert.strictEqual(a.toast(), 'Done', `batch leaked: toast said "${a.toast()}"`);
  assert.strictEqual(a.actuals(), start + 2);

  a.$('toastAct').click(); a.clock.tick(800);
  assert.strictEqual(a.actuals(), start + 1,
    'UNDO must revert ONLY C; A was already final on screen');
});

// A genuine burst must still undo as one unit.
check('C4 ', 'UNDO still reverts a whole uninterrupted burst', () => {
  const a = boot();
  const start = a.actuals();
  a.tapFirst(); a.clock.tick(400);
  a.tapFirst(); a.clock.tick(400);
  assert.strictEqual(a.toast(), '2 marked done', `toast=${a.toast()}`);
  assert.strictEqual(a.actuals(), start + 2);
  a.$('toastAct').click(); a.clock.tick(800);
  assert.strictEqual(a.actuals(), start, 'both should revert');
});

// Regression: the watchdog asserted "Could not save" for writes that landed.
check('C5 ', 'A slow-but-successful write is never reported as a failure', () => {
  const a = boot();
  const start = a.actuals();
  a.state.lag = 25000;                              // slower than the 20s watchdog
  a.tapFirst();

  a.clock.tick(20500);                              // watchdog fires first
  assert.ok(!/could not save/i.test(a.toast()),
            `asserted failure for a live write: "${a.toast()}"`);
  assert.ok(/taking longer/i.test(a.toast()), `toast was: "${a.toast()}"`);

  a.clock.tick(10000);                              // the real write lands
  assert.strictEqual(a.actuals(), start + 1, 'the write did land');
});

// Regression: taps vanished silently while a call was in flight.
check('C6 ', 'A tap during an in-flight save is acknowledged, not swallowed', () => {
  const a = boot();
  a.state.lag = 5000;
  a.tapFirst();
  a.clock.tick(100);
  const before = a.state.calls.length;
  a.tapFirst();                                     // second tap while busy
  assert.strictEqual(a.state.calls.length, before, 'must not fire a second call');
  assert.ok(/still saving/i.test(a.toast()), `silent drop; toast was "${a.toast()}"`);
});

check('C7 ', 'An empty exception reason is refused and keeps the sheet open', () => {
  const a = boot();
  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = '   ';
  a.$('shSave').click(); a.clock.tick(200);
  assert.ok(!a.$('shErr').hidden, 'error hint must show');
  assert.ok(a.$('sheet').classList.contains('up'), 'sheet must stay open');
});

// A reported task is still owed: it must stay visible and stay counted.
check('C8 ', 'A reported task stays on the list and inside the tally', () => {
  const a = boot();
  const before = a.rows();
  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = '-no key from PC';
  a.$('shSave').click(); a.clock.tick(500);
  assert.strictEqual(a.rows(), before, 'must not disappear');
  assert.strictEqual(a.win.document.querySelectorAll('.row.blocked').length, 1);
  assert.ok(/Reported:/.test(a.win.document.querySelector('.pill.blocked').textContent));
  assert.ok(/0 of 10 done/.test(a.$('tallyL').textContent),
            `tally was "${a.$('tallyL').textContent}"`);
});

check('C9 ', 'A bulk Done skips a task already reported as blocked', () => {
  const a = boot();
  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = 'no key'; a.$('shSave').click(); a.clock.tick(500);
  const blockedBefore = a.win.document.querySelectorAll('.row.blocked').length;
  assert.strictEqual(blockedBefore, 1);
  a.win.document.querySelectorAll('.bulk')[0].click();
  a.clock.tick(800);
  assert.strictEqual(a.win.document.querySelectorAll('.row.blocked').length, 1,
    'the reported task must survive a bulk Done');
});

// Task text reaches the DOM as text, never as markup.
check('C10', 'Task text and reasons are never injected as HTML', () => {
  const a = boot({
    master: D => [['IT Admin', 'it.executive@example.com', 'IT', 4242, 'D',
                   '<img src=x onerror=alert(1)> - Office', new D(2026, 8, 7), '', ''],
                  ['IT Admin', 'it.executive@example.com', 'IT', 4243, 'D',
                   'plain task', new D(2026, 8, 7), '', '']]
  });
  // Scoped to the rendered list - the page's own <script> tags are not injection.
  const main = a.$('vMain');
  assert.strictEqual(main.querySelectorAll('img').length, 0, 'no img element created');
  assert.strictEqual(main.querySelectorAll('script').length, 0, 'no script injected');

  // childNodes[0] is the task's own text node; .textContent would also sweep in
  // the frequency pill. The task ends " - Office" so it renders inside a round.
  const labels = [...a.win.document.querySelectorAll('.tick .txt')]
    .map(n => n.childNodes[0].textContent);
  assert.ok(labels.some(t => t === '<img src=x onerror=alert(1)> - Office'),
            `text not preserved verbatim: ${JSON.stringify(labels)}`);

  // Same for a doer-typed reason.
  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = '<b>bold</b>';
  a.$('shSave').click(); a.clock.tick(500);
  // Scope to the rendered list. The header legitimately contains <b> elements
  // (the Due today / Overdue / Done today counts), so a document-wide count
  // would report those as injection.
  assert.strictEqual(main.querySelectorAll('b').length, 0, 'reason must not become markup');
  assert.ok(/<b>bold<\/b>/.test(a.win.document.querySelector('.pill.blocked').textContent));
});

// --- C11 -------------------------------------------------------------------
// tester round 3 [High]: guard()/settle() share ONE watchdog variable. A slow
// write trips its own watchdog, which calls load(), which arms the SAME
// variable. When the write's late response finally lands, settle() sees a
// non-null watchdog, clears load()'s timer, and reports "Done" - leaving the
// in-flight read with no protection at all. If that read also hangs, the doer
// sits on the loading skeleton forever under a stale "Done" toast.
check('C11', 'A late write response must not disarm load()\'s watchdog', () => {
  const a = boot();
  a.state.lag = 30000;              // slow enough to trip its own 20s guard
  a.tapFirst();

  a.clock.tick(20500);              // write watchdog fires -> toast + load()
  assert.ok(/taking longer/i.test(a.toast()), `toast=${a.toast()}`);
  assert.strictEqual(a.view(), 'loading', 'load() should be in flight now');

  a.state.dead = true;              // the reconciling read hangs too (same bad wifi)
  a.clock.tick(10000);              // t=30.5s: the ORIGINAL write response lands
  a.clock.tick(30000);              // t=60s: load()'s own watchdog must have fired

  assert.notStrictEqual(a.view(), 'loading',
    'STUCK on the skeleton - the late write disarmed load()\'s watchdog');
  assert.strictEqual(a.view(), 'error', 'should surface a recoverable error');
});

// --- C12 -------------------------------------------------------------------
// Desktop build: clearing a day's tasks without touching the mouse is the whole
// point. J/K walk the rows and move real focus onto each row's <button>, which
// is what makes Enter/Space work natively. (jsdom does not synthesise a click
// from Enter on a focused button - that is browser behaviour - so this asserts
// the focus placement that Enter depends on, not Enter itself.)
check('C12', 'J/K walk the rows and put focus on the row button', () => {
  const a = boot();
  const key = k => a.win.document.dispatchEvent(
    new a.win.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));

  const rows = () => [...a.win.document.querySelectorAll('#vMain .row')];
  assert.ok(rows().length >= 3, 'need a few rows to walk');

  key('j');
  assert.ok(rows()[0].classList.contains('cursor'), 'first J should land on row 1');
  assert.strictEqual(a.win.document.activeElement, rows()[0].querySelector('.tick'),
    'focus must sit on the row button so Enter completes it');

  key('j'); key('j');
  assert.ok(rows()[2].classList.contains('cursor'), 'cursor should be on row 3');
  assert.strictEqual(rows().filter(r => r.classList.contains('cursor')).length, 1,
    'exactly one cursor at a time');

  key('k');
  assert.ok(rows()[1].classList.contains('cursor'), 'K should step back');

  // Must not run off either end.
  for (let i = 0; i < 50; i++) key('k');
  assert.ok(rows()[0].classList.contains('cursor'), 'clamps at the top');
  for (let i = 0; i < 200; i++) key('j');
  assert.ok(rows()[rows().length - 1].classList.contains('cursor'), 'clamps at the bottom');
});

// --- C13 -------------------------------------------------------------------
check('C13', 'X reports the cursor row; U undoes; neither eats typing', () => {
  const a = boot();
  const key = (k, target) => (target || a.win.document).dispatchEvent(
    new a.win.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));

  key('j');                                    // cursor on row 1
  key('x');
  a.clock.tick(300);
  assert.ok(a.$('sheet').classList.contains('up'), 'X should open the reason dialog');

  // While the dialog is open the keys belong to it - J must not move the cursor.
  const before = [...a.win.document.querySelectorAll('#vMain .row')]
    .findIndex(r => r.classList.contains('cursor'));
  key('j');
  const after = [...a.win.document.querySelectorAll('#vMain .row')]
    .findIndex(r => r.classList.contains('cursor'));
  assert.strictEqual(after, before, 'dialog must own the keyboard while open');

  // Typing a reason containing j / k / x / u must reach the textarea untouched.
  const ta = a.$('shWhy');
  ta.value = 'junk box unlocked';
  key('j', ta);
  assert.strictEqual(ta.value, 'junk box unlocked', 'keys must never eat typing');
  a.$('shSave').click(); a.clock.tick(500);
  assert.strictEqual(a.win.document.querySelectorAll('.row.blocked').length, 1);

  // U triggers UNDO only when an undo is actually on offer.
  const b = boot();
  const key2 = k => b.win.document.dispatchEvent(
    new b.win.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
  const start = b.actuals();
  key2('u');                                   // nothing to undo yet
  b.clock.tick(300);
  assert.strictEqual(b.actuals(), start, 'U with no undo offered must do nothing');

  b.tapFirst(); b.clock.tick(400);
  assert.strictEqual(b.actuals(), start + 1);
  key2('u'); b.clock.tick(800);
  assert.strictEqual(b.actuals(), start, 'U should undo the completion');
});

// --- C14 -------------------------------------------------------------------
// Three counts instead of one sentence (adapted from Tony's proposal). They
// have to MOVE as work is done - the first cut read the server's original
// count, so "Left today" would have sat at 10 while "Done today" climbed to 10.
check('C14', 'Header counts are live: left / overdue / done all track reality', () => {
  const a = boot();
  const st = () => ({ left: a.$('stToday').textContent,
                      over: a.$('stOverdue').textContent,
                      done: a.$('stDone').textContent });

  assert.deepStrictEqual(st(), { left: '10', over: '0', done: '0' }, JSON.stringify(st()));

  a.tapFirst(); a.clock.tick(500);
  assert.deepStrictEqual(st(), { left: '9', over: '0', done: '1' }, JSON.stringify(st()));

  a.tapFirst(); a.clock.tick(500);
  assert.deepStrictEqual(st(), { left: '8', over: '0', done: '2' }, JSON.stringify(st()));

  // UNDO must put the counts back too, not just the rows.
  a.$('toastAct').click(); a.clock.tick(800);
  assert.deepStrictEqual(st(), { left: '10', over: '0', done: '0' }, JSON.stringify(st()));

  // A reported task is still owed, so it stays in "left".
  a.skipFirst(); a.clock.tick(300);
  a.$('shWhy').value = 'no key'; a.$('shSave').click(); a.clock.tick(500);
  assert.strictEqual(a.$('stToday').textContent, '10', 'a blocked task is still owed');
});

// --- C15 -------------------------------------------------------------------
// An explicit in-flight indicator - previously nothing on screen said "working".
// Its lifecycle rides the watchdog, so show/hide is exactly-once by
// construction rather than a counter that drifts when a handler never fires.
check('C15', 'Spinner shows while saving and clears on success, failure and hang', () => {
  const a = boot();
  assert.ok(a.$('spin').hidden, 'idle at rest');

  a.state.lag = 5000;
  a.tapFirst();
  a.clock.tick(100);
  assert.ok(!a.$('spin').hidden, 'must be visible while the write is in flight');
  a.clock.tick(6000);
  assert.ok(a.$('spin').hidden, 'must clear on success');

  // A hang must not leave it spinning forever.
  const b = boot();
  b.state.dead = true;
  b.tapFirst();
  b.clock.tick(100);
  assert.ok(!b.$('spin').hidden, 'visible during the hang');
  // The write watchdog fires and immediately starts load() to reconcile, so the
  // spinner correctly STAYS on - something really is in flight.
  b.clock.tick(21000);
  assert.strictEqual(b.view(), 'loading', 'reconciling load should be running');
  assert.ok(!b.$('spin').hidden, 'still working, so still spinning');

  // It clears only when that load gives up too - and the doer gets an error
  // with a way out, not an eternal spinner.
  b.clock.tick(21000);
  assert.ok(b.$('spin').hidden, 'must clear once nothing is in flight');
  assert.strictEqual(b.view(), 'error', 'and the doer is told');
});

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
