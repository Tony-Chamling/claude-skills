/**
 * L2 oracle checks for Code.gs — runs the real Apps Script source inside a Node
 * vm with mocked Google globals. No deployment, no network.
 *
 *   node test_checklist.js
 *
 * Fixture: 503 REAL rows exported from
 *   "Master Check List - not to be filled by the doer [Migrated 27-Aug-2026 18.10]"
 * (the live sheet), covering the week of 2026-09-07 plus every row that carries
 * an Actual date.
 *
 * Every expected value was computed INDEPENDENTLY of this code — by hand, or by
 * a separate Python pass over the source .xlsx. A test whose expected value came
 * out of the app proves only that the app agrees with itself.
 */

'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const HERE = __dirname;

// The real Utilities.formatDate renders in Asia/Kolkata. toISOString() renders in
// UTC, which turns IST midnight into the PREVIOUS day — format from local parts,
// or every date assertion is silently off by one.
const pad2 = n => (n < 10 ? '0' : '') + n;
const TZ_FMT = {
  'yyyy-MM-dd': d => d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate())
};

// The fixture's open rows sit in the week of Mon 2026-09-07, so the clock inside
// the sandbox is pinned there. Without this, getMyTasks() looks for "today" and
// correctly finds nothing.
const FIXED_NOW = new Date(2026, 8, 7, 9, 30, 0).getTime();

const RAW = JSON.parse(fs.readFileSync(path.join(HERE, 'fixture_master.json'), 'utf8'));

// Live Doer List, verbatim — note "Legal Executive", whose 945 Master rows still
// say "Lega Executive". That drift is the point of O11.
const DOER_LIST = [
  ['', 'Department', 'Email Address'],
  ['Vivek Agarwal', 'Accounts', 'vivekagarwal@example.com'],
  ['IT Admin', 'IT', 'it.executive@example.com'],
  ['Account Executive', 'Accounts', 'accounts.executive@example.com'],
  ['Legal Executive', 'Legal', 'legal.executive@example.com'],
  ['PC', 'Admin', 'pc@example.com']
];

/**
 * Dates must be built with the sandbox's OWN Date constructor: a Node-realm Date
 * fails `x instanceof Date` inside the vm, and Code.gs gates on exactly that.
 * In real Apps Script the values come from one realm, so `instanceof Date` is
 * correct in production — this is a harness concern only.
 */
const reviveWith = D => row => row.map(v => {
  if (v && typeof v === 'object' && v.__date__) return new D(v.__date__);
  return v === null ? '' : v;
});

// ---------------------------------------------------------- GAS mocking ----

function makeSheet(name, rows) {
  const data = rows.map(r => r.slice());
  // A real sheet has a GRID that is separate from its content, and a new one is
  // 1000 rows tall. Writing past it throws. Modelling that is the only way to
  // test the truncation fix.
  let maxRows = Math.max(1000, rows.length);
  const sheet = {
    name, data, writes: [],
    getMaxRows: () => maxRows,
    insertRowsAfter: (after, n) => { maxRows += n; return sheet; },
    getLastRow: () => data.length,
    setFrozenRows: () => sheet,
    clear: () => { data.length = 0; return sheet; },
    getDataRange: () => sheet.getRange(1, 1, data.length, (data[0] || []).length),
    getRange(row, col, nRows = 1, nCols = 1) {
      return {
        getValues() {
          const out = [];
          for (let i = 0; i < nRows; i++) {
            const src = data[row - 1 + i] || [];
            const line = [];
            for (let j = 0; j < nCols; j++) {
              const v = src[col - 1 + j];
              line.push(v === undefined ? '' : v);
            }
            out.push(line);
          }
          return out;
        },
        setValues(vals) {
          if (row + vals.length - 1 > maxRows) {
            throw new Error('The number of rows in the range must be at least 1. (grid is ' +
                            maxRows + ', tried to write to ' + (row + vals.length - 1) + ')');
          }
          for (let i = 0; i < vals.length; i++) {
            const r = row - 1 + i;
            if (!data[r]) data[r] = [];
            for (let j = 0; j < vals[i].length; j++) data[r][col - 1 + j] = vals[i][j];
          }
          sheet.writes.push({ row, col, vals });
          return this;
        },
        setValue(v) { return this.setValues([[v]]); }
      };
    },
    appendRow(r) { data.push(r.slice()); }
  };
  return sheet;
}

function makeContext(opts = {}) {
  const ctx = { console };
  vm.createContext(ctx);

  const RealDate = vm.runInContext('Date', ctx);
  const fixture = RAW.map(reviveWith(RealDate));
  const masterRows = opts.master ? opts.master(RealDate) : fixture;

  // Pin the sandbox clock. Fake.prototype === RealDate.prototype, so every
  // `instanceof Date` in Code.gs keeps working.
  vm.runInContext(`(function () {
    var Real = Date, FIXED = ${opts.now || FIXED_NOW};
    function Fake(a, b, c, d, e, f, g) {
      switch (arguments.length) {
        case 0: return new Real(FIXED);
        case 1: return new Real(a);
        case 2: return new Real(a, b);
        case 3: return new Real(a, b, c);
        case 4: return new Real(a, b, c, d);
        case 5: return new Real(a, b, c, d, e);
        case 6: return new Real(a, b, c, d, e, f);
        default: return new Real(a, b, c, d, e, f, g);
      }
    }
    Fake.prototype = Real.prototype;
    Fake.now = function () { return FIXED; };
    Fake.parse = Real.parse; Fake.UTC = Real.UTC;
    Date = Fake;
  })();`, ctx);

  const master = makeSheet('Master', [
    ['Owner', 'Email of Person Accountable', 'Department', 'Task ID', 'Freq',
     'Task', 'Planned', 'Actual', 'Status'],
    ...masterRows
  ]);
  const sheets = { 'Master': master, 'Doer List': makeSheet('Doer List', DOER_LIST) };

  Object.assign(ctx, {
    Session: {
      getActiveUser: () => ({ getEmail: () => opts.email || '' }),
      getScriptTimeZone: () => opts.tz || 'Asia/Kolkata'
    },
    Logger: { log() {} },
    CacheService: { getScriptCache: () => ({ get: () => null, put() {} }) },
    SpreadsheetApp: {
      openById: (id) => {
        // Real Apps Script throws on a null/empty id. A mock that shrugs at it
        // hides exactly the class of bug where a default parameter never fires.
        if (!id || typeof id !== 'string') {
          throw new Error('Invalid argument: id (got ' + JSON.stringify(id) + ')');
        }
        return ({
          getSheetByName: n => sheets[n] || null,
          insertSheet(n) { sheets[n] = makeSheet(n, []); return sheets[n]; }
        });
      }
    },
    /* A lock that never fails is a decorative lock: the catch branch that
       returns {error:'busy'} would never run. lockOkFor lets a test grant N
       successful acquisitions and then refuse, the way real contention does. */
    LockService: {
      getScriptLock: () => ({
        waitLock() {
          if (opts.lockOkFor === undefined) return;
          if (ctx.__lockCalls === undefined) ctx.__lockCalls = 0;
          if (ctx.__lockCalls++ >= opts.lockOkFor) {
            throw new Error('Could not obtain lock after 20000ms.');
          }
        },
        releaseLock() { ctx.__released = (ctx.__released || 0) + 1; }
      })
    },
    Utilities: { formatDate: (d, tz, f) => (TZ_FMT[f] ? TZ_FMT[f](d) : String(d)) },
    ScriptApp: { getProjectTriggers: () => [], newTrigger: () => ({}) },
    HtmlService: {}
  });
  vm.runInContext(fs.readFileSync(path.join(HERE, 'Code.gs'), 'utf8'), ctx);
  ctx.__sheets = sheets;
  ctx.__fixture = fixture;
  ctx.__Date = RealDate;
  return ctx;
}

// ------------------------------------------------------------- the tests ----

// Every write now addresses a task by row AND Task ID - a row number alone is
// not a safe address once rows can shift under the client.
const T = i => ({ row: i.row, taskId: i.taskId });

let pass = 0, fail = 0;
function check(id, what, fn) {
  try { fn(); pass++; console.log(`  PASS  ${id}   ${what}`); }
  catch (e) { fail++; console.log(`  FAIL  ${id}   ${what}\n         ${e.message.split('\n')[0]}`); }
}

console.log('\nVKSG Checklist — oracle checks (L2), fixture = LIVE sheet\n');

// --- O1 ---------------------------------------------------------------------
// Independently computed by a separate Python pass over the live .xlsx:
// week Mon 2026-09-07..Sun 2026-09-13 holds 245 planned rows. The live MIS uses
// Col1 > Monday (strict) and returns 204 — blind to 41 Monday rows, 16.7%.
check('O1 ', 'Monday counted: week of 2026-09-07 = 245 planned, not 204', () => {
  const ctx = makeContext();
  const total = ctx.scoreWeek_(ctx.__fixture, new ctx.__Date(2026, 8, 7))
                   .reduce((s, r) => s + r.planned, 0);
  assert.strictEqual(total, 245, `got ${total}`);

  // Positive control: reproduce the LIVE strict-> window and prove it really
  // does return 204. Without this, "245" says nothing about the old behaviour.
  const from = new ctx.__Date(2026, 8, 7), to = new ctx.__Date(2026, 8, 14);
  const old = ctx.__fixture.filter(r => r[6] instanceof ctx.__Date && r[6] > from && r[6] < to).length;
  assert.strictEqual(old, 204, `positive control got ${old}`);
});

// --- O2 ---------------------------------------------------------------------
// By hand: 20 planned, 1 done, that 1 on time.
// Live MIS: onTime/done = 1/1 = 100% — a perfect score for doing 5% of the work.
// Standard OTD divides by PLANNED: 1/20 = 5.00%.
check('O2 ', 'On-time divides by PLANNED (20 planned, 1 on time = 5.00%)', () => {
  const ctx = makeContext({
    master: D => Array.from({ length: 20 }, (_, i) =>
      ['Vivek Agarwal', 'vivekagarwal@example.com', '', 100 + i, 'D', 'T' + i,
       new D(2026, 8, 8), i === 0 ? new D(2026, 8, 8) : '', ''])
  });
  const s = ctx.scoreWeek_(ctx.readMaster_(), new ctx.__Date(2026, 8, 7))[0];
  assert.strictEqual(s.planned, 20, `planned=${s.planned}`);
  assert.strictEqual(s.done, 1);
  assert.strictEqual(s.onTime, 1);
  assert.strictEqual(s.onTimeRate, 5, `onTimeRate=${s.onTimeRate}`);
  assert.strictEqual(s.doneRate, 5, `doneRate=${s.doneRate}`);
});

// --- O3 ---------------------------------------------------------------------
// Real row: planned 2026-06-29, actual 2026-08-25 — 57 days late. The live MIS
// requires Actual < weekEnd, so it counts as NEVER DONE, permanently. It must
// score done=1, onTime=0, late=1 in the week it was PLANNED.
check('O3 ', 'Late-but-done lands in its PLANNED week (done=1, onTime=0, late=1)', () => {
  const ctx = makeContext();
  const s = ctx.scoreWeek_(ctx.__fixture, new ctx.__Date(2026, 5, 29));
  assert.strictEqual(s.length, 1, `expected 1 doer, got ${s.length}`);
  assert.strictEqual(s[0].planned, 1);
  assert.strictEqual(s[0].done, 1);
  assert.strictEqual(s[0].onTime, 0);
  assert.strictEqual(s[0].late, 1);
  assert.strictEqual(s[0].doneRate, 100);
  assert.strictEqual(s[0].onTimeRate, 0);
});

// --- O4 ---------------------------------------------------------------------
// Live MIS: if(G4<>"",...) never fires — QUERY count returns 0, not "" — so a
// zero-planned week yields #DIV/0!. Must be defined, never NaN/Infinity.
check('O4 ', 'Zero planned -> 100/100; RAG bands correct; never NaN', () => {
  const ctx = makeContext();
  assert.strictEqual(ctx.scoreWeek_([], new ctx.__Date(2026, 8, 7)).length, 0);
  const s = ctx.scoreWeek_(
    [['X', 'x@y.com', '', 1, 'D', 't', new ctx.__Date(2026, 8, 8), '', '']],
    new ctx.__Date(2026, 8, 7))[0];
  assert.strictEqual(s.doneRate, 0);
  assert.ok(Number.isFinite(s.doneRate) && Number.isFinite(s.onTimeRate));
  assert.strictEqual(ctx.rag_(95), 'Green');
  assert.strictEqual(ctx.rag_(90), 'Green');
  assert.strictEqual(ctx.rag_(80), 'Amber');
  assert.strictEqual(ctx.rag_(70), 'Amber');
  assert.strictEqual(ctx.rag_(69.99), 'Red');
});

// --- O5 ---------------------------------------------------------------------
// By hand: Sheets treats a leading = + - @ as a formula and renders #ERROR!.
check('O5 ', 'Formula-injection guard on doer-typed reasons', () => {
  const ctx = makeContext();
  assert.strictEqual(ctx.safeCell_('-fridge was locked'), "'-fridge was locked");
  assert.strictEqual(ctx.safeCell_('=SUM(A1)'), "'=SUM(A1)");
  assert.strictEqual(ctx.safeCell_('+91 98300'), "'+91 98300");
  assert.strictEqual(ctx.safeCell_('@vivek'), "'@vivek");
  assert.strictEqual(ctx.safeCell_('no key from PC'), 'no key from PC');
  assert.strictEqual(ctx.safeCell_(''), '');
});

// --- O6 ---------------------------------------------------------------------
// Hand-read from the LIVE Master, IT Admin open on Mon 2026-09-07 — 10 rows:
//   Home  (5): Light, Fan, Electricity, Computer, Printer
//   Office(3): CCTV, Internet, Ness
//   School(2): Door/Classroom Bench, Fan/Switch & Socket
check('O6 ', 'IT Admin Monday collapses to 3 rounds (5/3/2), not 10 taps', () => {
  const ctx = makeContext({ email: 'it.executive@example.com' });
  const r = ctx.getMyTasks();
  assert.ok(r.ok, 'lookup failed: ' + r.error);
  assert.strictEqual(r.doer, 'IT Admin');
  assert.strictEqual(r.date, '2026-09-07', `date=${r.date}`);
  const byLoc = {};
  r.rounds.forEach(x => { byLoc[x.location] = x.items.length; });
  assert.strictEqual(r.rounds.length, 3, `rounds=${JSON.stringify(byLoc)}`);
  assert.strictEqual(byLoc.Home, 5, `Home=${byLoc.Home}`);
  assert.strictEqual(byLoc.Office, 3, `Office=${byLoc.Office}`);
  assert.strictEqual(byLoc.School, 2, `School=${byLoc.School}`);
  const total = r.routine.length + r.scheduled.length +
                r.rounds.reduce((s, x) => s + x.items.length, 0);
  assert.strictEqual(total, 10, `today total=${total}`);
});

// --- O7 ---------------------------------------------------------------------
// Script writes never re-enter onEdit (playbook c=0.9; caused a real half-update
// on 2026-08-20). markDone must itself write Actual AND Status AND the log.
check('O7 ', 'markDone stamps Actual + Status + log for every row, unaided', () => {
  const ctx = makeContext({ email: 'it.executive@example.com' });
  const items = ctx.getMyTasks().rounds.find(r => r.location === 'Home').items;
  const rows = items.map(i => i.row);
  assert.strictEqual(rows.length, 5);

  const res = ctx.markDone(items.map(T));
  assert.ok(res.ok, res.error);
  assert.strictEqual(res.stamped, 5, `stamped=${res.stamped}`);
  assert.strictEqual(res.logged, 5, `logged=${res.logged}`);

  const master = ctx.__sheets['Master'];
  rows.forEach(rn => {
    const row = master.data[rn - 1];
    assert.ok(row[7] instanceof ctx.__Date, `row ${rn}: Actual not stamped`);
    assert.strictEqual(row[8], 'Done', `row ${rn}: Status not set`);
  });
  assert.strictEqual(ctx.__sheets['App Log'].data.length, 6, 'header + 5 log rows');
  assert.ok(!ctx.getMyTasks().rounds.some(r => r.location === 'Home'),
            'Home round should disappear immediately');
});

// --- O8 ---------------------------------------------------------------------
// An exception must NOT stamp Actual — an unfinished task has to stay open and
// keep ageing, or the KPI silently counts it as delivered.
check('O8 ', 'Exception logs a reason and leaves Actual EMPTY', () => {
  const ctx = makeContext({ email: 'it.executive@example.com' });
  const it = ctx.getMyTasks().rounds[0].items[0];
  const row = it.row;

  assert.strictEqual(ctx.markException([T(it)], '').error, 'reason_required');

  const res = ctx.markException([T(it)], '-no access to the room');
  assert.ok(res.ok, res.error);
  assert.strictEqual(res.stamped, 0, 'must not stamp Actual');
  const m = ctx.__sheets['Master'].data[row - 1];
  assert.strictEqual(m[7], '', 'Actual must stay empty');
  assert.strictEqual(m[8], 'Not done');
  const log = ctx.__sheets['App Log'].data[1];
  assert.strictEqual(log[6], 'Not done');
  assert.strictEqual(log[7], "'-no access to the room", 'reason must be guarded');
});

// --- O9 ---------------------------------------------------------------------
check('O9 ', 'Cannot mark another doer\'s row, and double-submit is a no-op', () => {
  const ctx = makeContext({ email: 'it.executive@example.com' });
  const vivek = ctx.getMyTasks('vivekagarwal@example.com');
  assert.ok(vivek.ok && vivek.counts.today > 0, 'need a Vivek row to attempt');
  const theirItem = vivek.routine.concat(vivek.scheduled,
                     ...vivek.rounds.map(r => r.items))[0];
  const theirRow = theirItem.row;

  const res = ctx.markDone([T(theirItem)]);
  assert.strictEqual(res.stamped, 0, 'must refuse another doer\'s row');
  assert.strictEqual(res.rejected.length, 1);
  assert.strictEqual(res.rejected[0], theirRow);

  const mine = ctx.getMyTasks().rounds[0].items[0];
  assert.strictEqual(ctx.markDone([T(mine)]).stamped, 1);
  assert.strictEqual(ctx.markDone([T(mine)]).stamped, 0, 'double-submit must not re-stamp');
});

// --- O10 --------------------------------------------------------------------
check('O10', 'weekStart_ returns Monday for every day of a week', () => {
  const ctx = makeContext();
  for (let d = 7; d <= 13; d++) {
    const got = ctx.fmtDate_(ctx.weekStart_(new ctx.__Date(2026, 8, d)));
    assert.strictEqual(got, '2026-09-07', `${d} Sep -> ${got}`);
  }
  assert.strictEqual(ctx.fmtDate_(ctx.weekStart_(new ctx.__Date(2026, 8, 14))), '2026-09-14');
  assert.strictEqual(ctx.fmtDate_(ctx.weekStart_(new ctx.__Date(2026, 8, 6))), '2026-08-31');
});

// --- O11 --------------------------------------------------------------------
// LIVE DEFECT: the Doer List says "Legal Executive"; all 945 of that person's
// Master rows still say "Lega Executive". A name join shows them an empty
// screen. Matching on email must find their work anyway.
check('O11', 'Name drift (Lega vs Legal Executive) does not hide anyone\'s work', () => {
  const ctx = makeContext({ email: 'legal.executive@example.com' });
  const r = ctx.getMyTasks();
  assert.ok(r.ok, 'lookup failed: ' + r.error);
  assert.strictEqual(r.doer, 'Legal Executive');
  const seen = r.counts.today + r.counts.overdue;
  assert.ok(seen > 0, 'email join found no rows — name drift would have hidden them');

  // And scoring must not split one person into two buckets on the spelling.
  const wk = ctx.scoreWeek_(ctx.__fixture, new ctx.__Date(2026, 8, 7));
  const legal = wk.filter(x => /leg/i.test(x.doer));
  assert.strictEqual(legal.length, 1, `split into ${legal.length} buckets`);
});

// --- O12 --------------------------------------------------------------------
// Doers have no Sheet access, so a mis-tap is unfixable by the person who made
// it. Undo must clear Actual AND Status, log the reversal, and refuse anything
// that isn't this doer's own completion from today.
check('O12', 'Undo clears a same-day mis-tap, and refuses everything else', () => {
  const ctx = makeContext({ email: 'it.executive@example.com' });
  const it = ctx.getMyTasks().rounds[0].items[0];
  const row = it.row;

  assert.strictEqual(ctx.markDone([T(it)]).stamped, 1);
  const u = ctx.undoDone([T(it)]);
  assert.ok(u.ok, u.error);
  assert.strictEqual(u.cleared, 1, `cleared=${u.cleared}`);

  const m = ctx.__sheets['Master'].data[row - 1];
  assert.strictEqual(m[7], '', 'Actual must be cleared');
  assert.strictEqual(m[8], '', 'Status must be cleared');
  assert.strictEqual(ctx.__sheets['App Log'].data[2][6], 'Undone', 'reversal must be logged');

  // Back on the screen, so the doer can see it needs doing again.
  assert.ok(ctx.getMyTasks().rounds.some(r => r.items.some(i => i.row === row)),
            'undone task must reappear');

  // Never undo a task that was already open (nothing to reverse).
  assert.strictEqual(ctx.undoDone([T(it)]).cleared, 0, 'nothing to undo');

  // Never undo someone else's completion.
  const vivek = ctx.getMyTasks('vivekagarwal@example.com');
  const theirs = vivek.routine.concat(vivek.scheduled,
                   ...vivek.rounds.map(r => r.items))[0];
  ctx.markDone([T(theirs)], 'vivekagarwal@example.com');
  assert.strictEqual(ctx.undoDone([T(theirs)]).cleared, 0, 'must refuse another doer\'s row');
});

// --- O13 --------------------------------------------------------------------
// Undo must not reopen an OLD completion — that would let a doer rewrite an
// already-scored week. Only today's own taps are reversible.
check('O13', 'Undo refuses a completion from a previous day', () => {
  const ctx = makeContext({
    email: 'it.executive@example.com',
    master: D => [
      ['IT Admin', 'it.executive@example.com', 'IT', 900, 'W', 'Old thing - Office',
       new D(2026, 7, 24), new D(2026, 7, 25), 'Done']
    ]
  });
  const res = ctx.undoDone([{ row: 2, taskId: '900' }]);
  assert.ok(res.ok);
  assert.strictEqual(res.cleared, 0, 'must refuse a prior-day completion');
  assert.strictEqual(ctx.__sheets['Master'].data[1][8], 'Done', 'row must be untouched');
});

// --- O14 --------------------------------------------------------------------
// Lock contention. Until now LockService was stubbed to never fail, so the
// catch branch returning {error:'busy'} had NEVER executed in either tier —
// a guard that has never been seen to say NO is not a proven guard.
// Two doers tapping at the same instant is exactly what this must survive.
check('O14', 'Second concurrent writer is refused with busy, and writes NOTHING', () => {
  const ctx = makeContext({ email: 'it.executive@example.com', lockOkFor: 1 });
  const home = ctx.getMyTasks().rounds.find(r => r.location === 'Home').items.map(T);

  // Writer A gets the lock.
  const a = ctx.markDone(home.slice(0, 2));
  assert.ok(a.ok, 'first writer should succeed');
  assert.strictEqual(a.stamped, 2);

  const master = ctx.__sheets['Master'];
  const snapshot = master.data.map(r => r.slice());
  const logLen = ctx.__sheets['App Log'].data.length;

  // Writer B arrives while the lock is held.
  const b = ctx.markDone(home.slice(2));
  assert.strictEqual(b.ok, false, 'second writer must be refused');
  assert.strictEqual(b.error, 'busy', `got error=${b.error}`);

  // And must have written absolutely nothing — no half-applied batch.
  assert.strictEqual(ctx.__sheets['App Log'].data.length, logLen, 'no log rows on a busy refusal');
  for (let i = 0; i < snapshot.length; i++) {
    assert.deepStrictEqual(master.data[i].map(String), snapshot[i].map(String),
      `row ${i + 1} was modified during a busy refusal`);
  }

  // The same guard must hold on the exception and undo paths.
  const c = makeContext({ email: 'it.executive@example.com', lockOkFor: 0 });
  const r0 = T(c.getMyTasks().rounds[0].items[0]);
  assert.strictEqual(c.markException([r0], 'blocked').error, 'busy');
  assert.strictEqual(c.undoDone([r0]).error, 'busy');
  assert.strictEqual(c.__sheets['App Log'], undefined, 'busy must not even create the log tab');
});

// --- O15 --------------------------------------------------------------------
// The lock must be released on the happy path too, or the next writer is
// blocked forever. writeRows_ uses try/finally; prove the finally ran.
check('O15', 'Lock is released after a successful write', () => {
  const ctx = makeContext({ email: 'it.executive@example.com', lockOkFor: 99 });
  const rows = ctx.getMyTasks().rounds[0].items.map(T);
  ctx.markDone(rows.slice(0, 1));
  assert.strictEqual(ctx.__released, 1, 'releaseLock not called after markDone');
  ctx.markException(rows.slice(1, 2), 'blocked');
  assert.strictEqual(ctx.__released, 2, 'releaseLock not called after markException');
  ctx.undoDone(rows.slice(0, 1));
  assert.strictEqual(ctx.__released, 3, 'releaseLock not called after undoDone');
});

// --- O16 --------------------------------------------------------------------
// tester [High]: writeRows_ re-reads under the lock but only checks OWNERSHIP,
// never that the row still holds the task the client thinks it does. Insert a
// row above a cached row number and the next tap marks a DIFFERENT task done,
// while the one the doer actually tapped stays open and invisible.
check('O16', 'A shifted row is refused, not silently applied to the wrong task', () => {
  const ctx = makeContext({
    email: 'it.executive@example.com',
    master: D => [
      ['IT Admin', 'it.executive@example.com', 'IT', 5001, 'D', 'TASK-A',
       new D(2026, 8, 7), '', ''],
      ['IT Admin', 'it.executive@example.com', 'IT', 5002, 'D', 'TASK-B',
       new D(2026, 8, 7), '', '']
    ]
  });
  const before = ctx.getMyTasks();
  const a = before.routine.find(i => i.task === 'TASK-A');
  assert.ok(a, 'TASK-A should be on screen');
  assert.strictEqual(a.row, 2);

  // The generator (or an admin) inserts a row above, for the SAME doer.
  const M = ctx.__sheets['Master'].data;
  M.splice(1, 0, ['IT Admin', 'it.executive@example.com', 'IT', 9999, 'D',
                  'TASK-URGENT', new ctx.__Date(2026, 8, 7), '', '']);

  // The client still holds row 2, believing it is TASK-A. It is now TASK-URGENT.
  const res = ctx.markDone([T(a)]);
  assert.strictEqual(res.stamped, 0, 'must refuse a row whose task no longer matches');
  assert.strictEqual(String(M[1][5]), 'TASK-URGENT');
  assert.strictEqual(String(M[1][7]), '', 'TASK-URGENT must NOT be stamped');
  assert.strictEqual(String(M[2][5]), 'TASK-A');
  assert.strictEqual(String(M[2][7]), '', 'TASK-A must also stay open, not silently done');
});

// --- O17 --------------------------------------------------------------------
// tester [High]: writeRows_ never checks the Planned date, so a future-dated
// task can be completed today. getMyTasks correctly hides it, but
// google.script.run is callable straight from the browser console by any
// authenticated doer — so the UI is not a gate. This is the same "% done"
// gaming this rewrite exists to eliminate.
check('O17', 'A future-dated task cannot be completed early', () => {
  const ctx = makeContext({
    email: 'it.executive@example.com',
    master: D => [
      ['IT Admin', 'it.executive@example.com', 'IT', 7001, 'Y', 'Next year thing',
       new D(2027, 5, 1), '', ''],
      ['IT Admin', 'it.executive@example.com', 'IT', 7002, 'D', 'Due today',
       new D(2026, 8, 7), '', ''],
      // month index 7 = August. (8 would be September, and new Date(2026,8,31)
      // silently rolls over to 1 October - a FUTURE date the guard rejects.)
      ['IT Admin', 'it.executive@example.com', 'IT', 7003, 'W', 'Overdue thing',
       new D(2026, 7, 31), '', '']
    ]
  });
  // Never shown on screen...
  const shown = ctx.getMyTasks();
  assert.ok(!JSON.stringify(shown).includes('Next year thing'), 'future task must not render');

  // ...and must not be writable either.
  const future = { row: 2, taskId: '7001' };
  assert.strictEqual(ctx.markDone([future]).stamped, 0, 'future task must be refused');
  assert.strictEqual(String(ctx.__sheets['Master'].data[1][7]), '', 'no Actual on a future row');

  // Today and overdue must still work.
  assert.strictEqual(ctx.markDone([{ row: 3, taskId: '7002' }]).stamped, 1, 'today must work');
  assert.strictEqual(ctx.markDone([{ row: 4, taskId: '7003' }]).stamped, 1, 'overdue must work');
});

// --- O19 --------------------------------------------------------------------
// tester [Low]: Number() coerces 74.9, [74] and "0x4A" into row numbers. Not
// exploitable (the Task-ID re-check still gates the write), but what real Apps
// Script does with getRange(74.9, ...) is unknown from here. Reject instead.
check('O19', 'parseTarget_ rejects non-integer and coerced row values', () => {
  const ctx = makeContext();
  const bad = [
    { row: 74.9, taskId: '5001' }, { row: [74], taskId: '5001' },
    { row: '0x4A', taskId: '5001' }, { row: 0, taskId: '5001' },
    { row: 1, taskId: '5001' }, { row: -3, taskId: '5001' },
    { row: NaN, taskId: '5001' }, { row: Infinity, taskId: '5001' },
    { row: 5, taskId: '' }, { row: 5, taskId: '   ' },
    { row: 5, taskId: null }, { row: 5 }, { row: 5, taskId: undefined },
    2, '2', null, undefined, [], 'x'
  ];
  bad.forEach(x => assert.strictEqual(ctx.parseTarget_(x), null,
    `should reject ${JSON.stringify(x)}`));

  // ...and still accepts the real shapes the client actually sends.
  // Compare fields, not objects: deepStrictEqual compares prototypes, and a
  // vm-realm object is never reference-equal to a Node-realm literal.
  const ok = (input, row, taskId) => {
    const r = ctx.parseTarget_(input);
    assert.ok(r, `should accept ${JSON.stringify(input)}`);
    assert.strictEqual(r.row, row);
    assert.strictEqual(r.taskId, taskId);
  };
  ok({ row: 74, taskId: '5001' }, 74, '5001');
  ok({ row: '74', taskId: 5001 }, 74, '5001');   // Task IDs arrive as numbers from Sheets
  ok({ row: 2, taskId: '1' }, 2, '1');
});

// --- O20 --------------------------------------------------------------------
// Measured on the live sheet 2026-09-03: Planned is at exactly midnight in
// 259/259 completed rows; Actual is at midnight in 0/259 - it always carries a
// timestamp. The live query's `Col2 <= Col1` therefore compares 18:34 against
// 00:00 and calls same-day work LATE. 146 of 259 completions are misclassified
// that way, which is why every doer's on-time KPI reads -100 every week.
// Compare DAY to DAY, never datetime to date.
check('O20', 'A task finished at 18:34 on its due date is ON TIME, not late', () => {
  const ctx = makeContext({
    master: D => [
      // due Tue 8 Sep, finished the same evening -> on time
      ['IT Admin', 'it.executive@example.com', 'IT', 8001, 'D', 'same day',
       new D(2026, 8, 8), new D(2026, 8, 8, 18, 34, 48), 'Done'],
      // finished a minute after midnight the NEXT day -> genuinely late
      ['IT Admin', 'it.executive@example.com', 'IT', 8002, 'D', 'next day',
       new D(2026, 8, 8), new D(2026, 8, 9, 0, 1, 0), 'Done'],
      // finished the day before -> on time
      ['IT Admin', 'it.executive@example.com', 'IT', 8003, 'D', 'early',
       new D(2026, 8, 8), new D(2026, 8, 7, 9, 0, 0), 'Done']
    ]
  });
  const s = ctx.scoreWeek_(ctx.readMaster_(), new ctx.__Date(2026, 8, 7))[0];
  assert.strictEqual(s.planned, 3);
  assert.strictEqual(s.done, 3);
  assert.strictEqual(s.onTime, 2, `onTime=${s.onTime} - same-day work must count as on time`);
  assert.strictEqual(s.late, 1, `late=${s.late} - only the next-day one is late`);
  assert.strictEqual(s.onTimeRate, 66.67);

  // The live query's comparison, reproduced, to prove it really is different.
  const rowsRaw = ctx.readMaster_();
  const naive = rowsRaw.filter(r => r[7] <= r[6]).length;
  assert.strictEqual(naive, 1, 'datetime-vs-date would credit only the early one');
});

// --- O21 --------------------------------------------------------------------
// computeScores() had never been executed - not in a test, not anywhere. It is
// the one function that CLEARS AND REWRITES a whole tab, and it is the KPI half
// that is worth shipping regardless of whether any doer opens the app. An
// untested function that rewrites a sheet is not something to first run live.
check('O21', 'computeScores writes a correct Scores tab and only plain values', () => {
  const ctx = makeContext();
  const res = ctx.computeScores(3);
  assert.ok(res.ok, 'should not throw');
  assert.strictEqual(res.weeks, 3);

  const sh = ctx.__sheets['Scores Computed'];
  assert.ok(sh, 'Scores Computed tab must be created');

  const header = sh.data[0];
  assert.deepStrictEqual(header.map(String),
    ['Doer', 'Week Start', 'Planned', 'Done', 'On Time', 'Late',
     'Still Open', '% Done', '% On Time', 'RAG']);
  assert.strictEqual(sh.data.length - 1, res.rows, 'row count must match what it reports');

  // Nothing written may be a formula - the whole point is plain values with no
  // IMPORTRANGE and no 1000-row ceiling.
  sh.data.slice(1).forEach((r, i) => {
    r.forEach(v => {
      if (typeof v === 'string') {
        assert.ok('=+-@'.indexOf(v.charAt(0)) === -1,
          `row ${i + 2} would be parsed as a formula: ${v}`);
      }
    });
    assert.ok(['Green', 'Amber', 'Red'].indexOf(String(r[9])) !== -1, `bad RAG: ${r[9]}`);
    assert.ok(Number.isFinite(Number(r[7])) && Number.isFinite(Number(r[8])), 'rates must be numeric');
    assert.strictEqual(Number(r[3]), Number(r[4]) + Number(r[5]),
      'done must equal onTime + late');
    assert.strictEqual(Number(r[2]), Number(r[3]) + Number(r[6]),
      'planned must equal done + still open');
  });

  // It must agree with scoreWeek_ for the current week rather than drifting.
  const wk = ctx.fmtDate_(ctx.weekStart_(new ctx.__Date()));
  const direct = ctx.scoreWeek_(ctx.__fixture, ctx.weekStart_(new ctx.__Date()));
  const written = sh.data.slice(1).filter(r => String(r[1]) === wk);
  assert.strictEqual(written.length, direct.length, `week ${wk} row count differs`);
  direct.forEach(d => {
    const row = written.find(r => String(r[0]) === d.doer);
    assert.ok(row, `missing ${d.doer}`);
    assert.strictEqual(Number(row[2]), d.planned);
    assert.strictEqual(Number(row[7]), d.doneRate);
  });

  // Re-running must replace, never append - it clears first.
  const before = sh.data.length;
  ctx.computeScores(3);
  assert.strictEqual(ctx.__sheets['Scores Computed'].data.length, before,
    'a second run must not double the rows');
});

// --- O23 --------------------------------------------------------------------
// Found by actually LOOKING at computeScores output on the live sheet: week of
// 2026-08-17, Vivek 6 planned / 6 done / 0 on time -> scored GREEN, because the
// light watched completion only. Two KRAs means the light must reflect the
// worse of the two, or "all done, all late" reads as a clean week.
check('O23', 'RAG reflects the WORSE of done and on-time, not just done', () => {
  const ctx = makeContext({
    master: D => [
      // everything done, every one of them late
      ['Vivek Agarwal', 'vivekagarwal@example.com', 'A', 1, 'D', 'a',
       new D(2026, 8, 8), new D(2026, 8, 30), 'Done'],
      ['Vivek Agarwal', 'vivekagarwal@example.com', 'A', 2, 'D', 'b',
       new D(2026, 8, 9), new D(2026, 8, 30), 'Done'],
      // a clean week for someone else
      ['IT Admin', 'it.executive@example.com', 'IT', 3, 'D', 'c',
       new D(2026, 8, 8), new D(2026, 8, 8, 17, 0), 'Done'],
      ['IT Admin', 'it.executive@example.com', 'IT', 4, 'D', 'd',
       new D(2026, 8, 9), new D(2026, 8, 9, 17, 0), 'Done']
    ]
  });
  const s = ctx.scoreWeek_(ctx.readMaster_(), new ctx.__Date(2026, 8, 7));
  const vivek = s.find(x => x.doer === 'Vivek Agarwal');
  const it = s.find(x => x.doer === 'IT Admin');

  assert.strictEqual(vivek.doneRate, 100, 'all work was done');
  assert.strictEqual(vivek.onTimeRate, 0, 'none of it on time');
  assert.strictEqual(vivek.rag, 'Red', 'all-done-but-all-late must NOT be Green');

  assert.strictEqual(it.doneRate, 100);
  assert.strictEqual(it.onTimeRate, 100);
  assert.strictEqual(it.rag, 'Green', 'a genuinely clean week is still Green');
});

// --- O24 --------------------------------------------------------------------
// computeScores only ever READS Master and only ever writes its own tab, so it
// is safe to point at a different workbook - which is how you score the LIVE
// sheet while the doer app still runs against the sandbox. The Scores tab must
// land in the workbook it scored, not in CONFIG.SHEET_ID.
check('O24', 'computeScores can score another workbook and never touches Master', () => {
  const ctx = makeContext();
  const masterBefore = ctx.__sheets['Master'].data.map(r => r.slice());

  const res = ctx.computeScores(3, 'OTHER-BOOK-ID');
  assert.ok(res.ok);
  assert.strictEqual(res.sheetId, 'OTHER-BOOK-ID', 'must report which book it scored');
  assert.ok(ctx.__sheets['Scores Computed'], 'Scores tab created');

  // Master must be byte-for-byte untouched - this function must never write to it.
  const masterAfter = ctx.__sheets['Master'].data;
  assert.strictEqual(masterAfter.length, masterBefore.length);
  for (let i = 0; i < masterBefore.length; i++) {
    assert.deepStrictEqual(masterAfter[i].map(String), masterBefore[i].map(String),
      `computeScores modified Master row ${i + 1}`);
  }

  // A missing Master tab in the target book must fail loudly, not silently.
  const bad = makeContext();
  delete bad.__sheets['Master'];
  assert.throws(() => bad.computeScores(1, 'EMPTY-BOOK'), /Missing tab/);
});

// --- O25 --------------------------------------------------------------------
// The feed replaces the live DATA tab, whose formula =Master!G1:G12266 spills
// into a 1000-row grid and so delivers 999 of 12,265 rows. The GRID must grow.
// The 503-row fixture never exceeds the 1000 default, so this uses 1,500
// synthetic rows - otherwise the check could not fail for the reason it claims.
check('O25', 'Feed grows the grid past 1000 rows instead of truncating', () => {
  const N = 1500;
  const ctx = makeContext({
    master: D => Array.from({ length: N }, (_, i) =>
      ['IT Admin', 'it.executive@example.com', 'IT', 1000 + i, 'D', 'task ' + i,
       new D(2026, 8, 7), '', ''])
  });
  const before = ctx.__sheets['Master'].getMaxRows();
  assert.ok(before >= N, 'source grid sanity');

  const res = ctx.writeMisFeed('all');
  assert.ok(res.ok);
  assert.strictEqual(res.mode, 'all');
  assert.strictEqual(res.rows, N, `wrote ${res.rows} of ${N}`);

  const sh = ctx.__sheets['MIS Feed'];
  assert.strictEqual(sh.data.length - 1, N, 'every row must land');
  assert.ok(sh.getMaxRows() > 1000, `grid never grew (${sh.getMaxRows()})`);
  assert.deepStrictEqual(sh.data[0].map(String), ['Planned', 'Actual', 'Owner']);
});

// --- O26 --------------------------------------------------------------------
// Modes, on a fixture whose counts are known by construction: 3 completed,
// 4 open and past due, 5 open and not yet due. "Today" is pinned to 2026-09-07.
check('O26', 'Modes select exactly the right rows (3 done, 4 overdue, 5 future)', () => {
  const build = D => {
    const rows = [];
    for (let i = 0; i < 3; i++)                       // done, planned in the past
      rows.push(['IT Admin', 'it.executive@example.com', 'IT', 100 + i, 'D',
                 'done ' + i, new D(2026, 8, 1), new D(2026, 8, 2), 'Done']);
    for (let i = 0; i < 4; i++)                       // open AND past due
      rows.push(['IT Admin', 'it.executive@example.com', 'IT', 200 + i, 'D',
                 'overdue ' + i, new D(2026, 8, 3), '', '']);
    for (let i = 0; i < 5; i++)                       // open, not yet due
      rows.push(['IT Admin', 'it.executive@example.com', 'IT', 300 + i, 'D',
                 'future ' + i, new D(2026, 8, 10), '', '']);
    return rows;
  };
  const count = mode => makeContext({ master: build }).writeMisFeed(mode).rows;

  assert.strictEqual(count('all'), 12, 'all');
  assert.strictEqual(count('done'), 3, 'done');
  assert.strictEqual(count('overdue'), 4, 'overdue');
  assert.strictEqual(count('done+overdue'), 7, 'done + overdue');
  assert.strictEqual(count(), 12, 'no mode defaults to all');

  // A task planned TODAY and not done is neither complete nor past due, so
  // done+overdue excludes it. That is the documented caveat, pinned here.
  const ctx = makeContext({
    master: D => [['IT Admin', 'it.executive@example.com', 'IT', 900, 'D',
                   'due today, open', new D(2026, 8, 7), '', '']]
  });
  assert.strictEqual(ctx.writeMisFeed('done+overdue').rows, 0,
    'due-today-and-open is excluded - the current week is understated');
  assert.strictEqual(ctx.writeMisFeed('all').rows, 1, "but 'all' keeps it");
});

// --- O27 --------------------------------------------------------------------
// Shape and content of what the MIS actually consumes.
check('O27', 'Feed emits Planned / Actual / Owner with names, blanks preserved', () => {
  const ctx = makeContext();
  ctx.writeMisFeed('all');
  const sh = ctx.__sheets['MIS Feed'];
  const body = sh.data.slice(1);

  assert.strictEqual(body[0].length, 3, 'exactly three columns');
  assert.ok(body.every(r => r[0] instanceof ctx.__Date), 'Planned is a real Date');
  assert.ok(body.every(r => r[1] === '' || r[1] instanceof ctx.__Date),
            'Actual is a Date or blank, never a string');

  // Owner must be the NAME - the MIS filters Col3='Suvendu Mukherjee'.
  const owners = [...new Set(body.map(r => String(r[2])))];
  assert.ok(owners.indexOf('IT Admin') !== -1, owners.join('|'));
  assert.ok(!/@/.test(owners.join('')), 'Owner must be the name, not the email');

  // Open rows must survive: they are the denominator count(Col1) relies on.
  assert.ok(body.filter(r => r[1] === '').length > 0,
            'no open rows means % done reads 100 forever');
});

// --- O28 --------------------------------------------------------------------
// MEASURED on the live sheet 2026-09-04: getLastRow() reports 50,500 while only
// 12,266 rows carry task data. getLastRow counts the furthest row with anything
// in ANY column, so a plain read pulled 454,500 cells to use 110,394 - 76%
// waste on every page load. Bound the read by the Task ID column instead.
check('O28', 'Master read is bounded by real task rows, not the padded grid', () => {
  const ctx = makeContext({
    master: D => {
      const rows = [];
      for (let i = 0; i < 10; i++) {
        rows.push(['IT Admin', 'it.executive@example.com', 'IT', 500 + i, 'D',
                   'task ' + i, new D(2026, 8, 7), '', '']);
      }
      // 200 rows of padding whose only content sits in a column PAST the nine
      // the app reads - exactly what inflates getLastRow on the live sheet.
      for (let i = 0; i < 200; i++) {
        const pad = ['', '', '', '', '', '', '', '', '', '', 'buddy@example.com'];
        rows.push(pad);
      }
      return rows;
    }
  });

  const sh = ctx.__sheets['Master'];
  assert.strictEqual(sh.getLastRow(), 211, 'grid really is padded (header + 10 + 200)');

  const rows = ctx.readMaster_();
  assert.strictEqual(rows.length, 10,
    `read ${rows.length} rows - padding was not excluded`);
  assert.ok(rows.every(r => String(r[3]).trim() !== ''), 'every row has a Task ID');  // col D

  // And the app on top of it must still be correct.
  const t = ctx.getMyTasks('it.executive@example.com');
  assert.strictEqual(t.counts.today, 10);
});

// --- O22 --------------------------------------------------------------------
check('O22', 'computeScores survives an empty sheet and a doer with no rows', () => {
  const empty = makeContext({ master: () => [] });
  const res = empty.computeScores(2);
  assert.ok(res.ok, 'must not throw on an empty Master');
  assert.strictEqual(res.rows, 0);
  assert.strictEqual(empty.__sheets['Scores Computed'].data.length, 1, 'header only');
});

// --- O18 --------------------------------------------------------------------
// tester (architecture): dayStart_/sameDay_/weekStart_ use native Date field
// accessors, which resolve in the APPS SCRIPT PROJECT's timezone - not
// CONFIG.TZ, which only feeds Utilities.formatDate. A wrong project timezone
// shifts every "today", every "overdue" and the Monday week-start silently,
// for every doer, all day. checkSetup must SAY SO rather than assume.
check('O18', 'checkSetup detects a wrong project timezone instead of assuming', () => {
  const good = makeContext({ tz: 'Asia/Kolkata' }).checkSetup();
  assert.strictEqual(good.ok, true, 'matching timezone should pass');

  const bad = makeContext({ tz: 'America/New_York' }).checkSetup();
  assert.strictEqual(bad.ok, false, 'mismatched timezone MUST be reported');
  assert.ok(/MISMATCH/.test(bad.message), `did not warn: ${bad.message}`);
  assert.ok(bad.message.indexOf('America/New_York') !== -1, 'should name the actual timezone');
});

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
