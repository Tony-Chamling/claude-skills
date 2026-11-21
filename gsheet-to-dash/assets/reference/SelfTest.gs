/**
 * Sandbox self-test helpers. Paste as a SEPARATE script file in the editor.
 * NOT part of the app - do not carry these into the live sheet.
 *
 * Tony (mis@example.com) is on the Doer List but owns zero Master rows,
 * so the app correctly shows him an empty screen. These add one row of his own
 * so the full tap -> done -> undo loop can be exercised, then take it away again.
 */

var SELFTEST_ID = 'SELFTEST-1';

/**
 * 1. Run this first. Confirms the script can see the sheet and the clock is right.
 *
 * Every step is timed. A slow run used to be a mystery - "still running" told us
 * nothing about WHICH call was slow, so the guessing started. Now the log says.
 * It also reports whether this project is running the CURRENT Code.gs: the
 * bounded read only exists in the new one, so its absence explains a slow run
 * without anyone having to diff two files by eye.
 */
function t1_checkEverything() {
  var t0 = Date.now(), mark = t0, out = [];

  /** Append a result line, tagged with how long that step took. */
  function lap(label, value) {
    var now = Date.now();
    out.push(label + ' : ' + value + '   [' + ((now - mark) / 1000).toFixed(1) + 's]');
    mark = now;
  }

  var bounded = (typeof lastTaskRow_ === 'function');
  out.push('Sheet ID in CONFIG : ' + CONFIG.SHEET_ID);
  out.push('Code.gs version    : ' + (bounded
    ? 'CURRENT (bounded read present)'
    : 'STALE - no lastTaskRow_, so every read pulls the full grid'));

  lap('Timezone           ', checkSetup().message);

  var sh = sheet_(CONFIG.MASTER);
  var reported = sh.getLastRow();
  lap('getLastRow         ', reported);

  var realLast = bounded ? lastTaskRow_(sh, reported) : reported;
  lap('Last task row      ', realLast + ' (a full read touches ' +
      Math.round((realLast - 1) * 9 / 1000) + 'k cells, not ' +
      Math.round((reported - 1) * 9 / 1000) + 'k)');

  var me = Session.getActiveUser().getEmail();
  var doer = resolveDoer_(me);
  lap('Doer List match    ', me + ' -> ' +
      (doer ? doer.name + ' (' + doer.dept + ')' : 'NOT FOUND'));

  var it = getMyTasks('it.executive@example.com');
  lap('IT Admin lookup    ', 'ok=' + it.ok +
      ' today=' + (it.counts ? it.counts.today : '-') +
      ' overdue=' + (it.counts ? it.counts.overdue : '-') +
      ' rounds=' + (it.rounds ? it.rounds.length : '-'));

  out.push('');
  out.push('TOTAL              : ' + ((Date.now() - t0) / 1000).toFixed(1) + 's');

  Logger.log(out.join('\n'));
  return out.join('\n');
}

/** 2. Gives you one task due today, so the phone screen has something to tap. */
function t2_giveMeATestTask() {
  var me = Session.getActiveUser().getEmail();
  var doer = resolveDoer_(me);
  if (!doer) throw new Error('You are not on the Doer List: ' + me);

  t3_removeTestTask();                       // never leave two behind

  var sh = sheet_(CONFIG.MASTER);
  var row = sh.getLastRow() + 1;
  sh.getRange(row, 1, 1, 9).setValues([[
    doer.name, doer.email, doer.dept, SELFTEST_ID, 'D',
    'SELF TEST - tap me, then undo me', new Date(), '', ''
  ]]);
  Logger.log('Added test row ' + row + '. Reload the web app.');
  return 'Added at row ' + row + '. Reload the web app.';
}

/** 3. Run when you are done. Removes the test row whatever state it is in. */
function t3_removeTestTask() {
  var sh = sheet_(CONFIG.MASTER);
  var last = sh.getLastRow();
  if (last < 2) return 'nothing to remove';
  var ids = sh.getRange(2, 4, last - 1, 1).getValues();
  var removed = 0;
  for (var i = ids.length - 1; i >= 0; i--) {          // bottom-up, so rows do not shift
    if (String(ids[i][0]).trim() === SELFTEST_ID) { sh.deleteRow(i + 2); removed++; }
  }
  Logger.log('Removed ' + removed + ' test row(s).');
  return 'Removed ' + removed + ' test row(s).';
}

/**
 * 5. Score the TEST BED and write its Scores Computed tab there.
 *
 * The editor's Run dropdown cannot pass arguments, hence this wrapper.
 *
 * SAFE against live: computeScores only READS Master and only writes its own
 * tab. It never modifies a task row. The doer app keeps pointing wherever
 * CONFIG.SHEET_ID says - this does not repoint it.
 *
 * The TEST BED is a full copy of the live sheet WITH its real completions, made
 * 2026-09-04, so these numbers mean something. The OLD sandbox
 * (OLD_SANDBOX_SHEET_ID_HERE) is a copy of the older original and has almost none - every row
 * there reads 0 / Red. Do not judge KPI work against it.
 */
// The TEST BED gets everything by default. LIVE is named but deliberately
// unused - nothing here writes to it unless you call t9 on purpose.
var TESTBED_SHEET_ID = 'TEST_BED_SHEET_ID_HERE';
var LIVE_SHEET_ID    = 'LIVE_SHEET_ID_HERE';   // real sheet. Only t9 touches it.

function t5_scoreTheTestBed() {
  // An older Code.gs silently IGNORES the second argument and scores whatever
  // CONFIG.SHEET_ID points at - which happened for real on 2026-09-04 and
  // produced a Scores tab full of zeros in the sandbox. Fail loudly instead.
  if (computeScores.length < 2) {
    throw new Error(
      'The Code.gs in this project is out of date: computeScores does not ' +
      'accept a source workbook, so this would silently score ' +
      CONFIG.SHEET_ID + ' instead of the test bed. Paste the current ' +
      'Code.gs, save, then run this again.');
  }

  var r = computeScores(8, TESTBED_SHEET_ID);
  if (r.sheetId !== TESTBED_SHEET_ID) {
    throw new Error('Scored ' + r.sheetId + ' but expected ' + TESTBED_SHEET_ID);
  }
  var msg = 'Scored ' + r.sheetId + '\n' +
            r.weeks + ' weeks -> ' + r.rows + ' score rows written to "' +
            CONFIG.SCORES + '"\nMaster was not modified.';
  Logger.log(msg);
  return msg;
}

/** 6. Same, but for whatever CONFIG.SHEET_ID currently points at. */
function t6_scoreConfiguredSheet() {
  var r = computeScores(8);
  var msg = 'Scored ' + r.sheetId + '\n' +
            r.weeks + ' weeks -> ' + r.rows + ' score rows.';
  Logger.log(msg);
  return msg;
}

/**
 * 7. Write the MIS feed (Planned / Actual / Owner) to the TEST BED.
 *
 * Replaces what the broken `DATA` tab was meant to provide. DATA's formula
 * `=Master!G1:G12266` spills into a 1000-row grid, so it delivers 999 of 12,265
 * rows and every MIS number is computed from that 8.1% slice. This writes plain
 * values and grows the grid to fit.
 *
 * Repoint the MIS sheets' IMPORTRANGE at `MIS Feed!A1:C` once you are happy.
 */
function t7_feedTestBed_all() {
  if (writeMisFeed.length < 3) {
    throw new Error('Code.gs is out of date: writeMisFeed does not take a mode. ' +
                    'Paste the current Code.gs, save, then run this again.');
  }
  var r = writeMisFeed('all', null, TESTBED_SHEET_ID);
  var msg = 'Fed ' + r.sheetId + ' | mode=' + r.mode +
            ' -> ' + r.rows + ' rows in "' + r.tab + '"';
  Logger.log(msg);
  return msg;
}

/**
 * 8. Same, but ONLY completions plus anything past its due date - i.e.
 * everything that has happened or should have. Drops the ~10,000 future rows
 * the generator wrote out to 2033.
 *
 * WARNING: the CURRENT week is understated. A task planned later this week and
 * not yet done is neither complete nor past due, so it is excluded - and the
 * MIS would not count it as planned. Use t7 if the MIS must compute % done.
 */
function t8_feedTestBed_doneAndOverdue() {
  var r = writeMisFeed('done+overdue', null, TESTBED_SHEET_ID);
  var msg = 'Fed ' + r.sheetId + ' | mode=' + r.mode +
            ' -> ' + r.rows + ' rows in "' + r.tab + '"';
  Logger.log(msg);
  return msg;
}

/** 4. What actually landed. Run after tapping in the app. */
function t4_whatHappened() {
  var sh = sheet_(CONFIG.MASTER);
  var last = sh.getLastRow();
  var vals = sh.getRange(2, 1, last - 1, 9).getValues();
  var line = 'test row: not found';
  for (var i = 0; i < vals.length; i++) {
    if (String(vals[i][C.TASKID]).trim() === SELFTEST_ID) {
      line = 'test row ' + (i + 2) +
             ' | Actual=' + (vals[i][C.ACTUAL] || '(empty)') +
             ' | Status=' + (vals[i][C.STATUS] || '(empty)');
    }
  }
  var logSh = ss_().getSheetByName(CONFIG.LOG);
  var logLine = logSh
    ? 'App Log rows: ' + (logSh.getLastRow() - 1) +
      ' | last: ' + logSh.getRange(logSh.getLastRow(), 1, 1, 8).getValues()[0].join(' / ')
    : 'App Log tab: not created yet (no writes have happened)';

  Logger.log(line + '\n' + logLine);
  return line + '\n' + logLine;
}

/**
 * 9. THE ONLY function here that writes to the REAL sheet. Everything else
 * targets the test bed. Do not run this while you are still testing.
 */
function t9_scoreTheRealLiveSheet_DANGER() {
  var r = computeScores(8, LIVE_SHEET_ID);
  var msg = 'Wrote to the REAL sheet ' + r.sheetId + ' | ' + r.rows + ' score rows.';
  Logger.log(msg);
  return msg;
}

/**
 * 10. The exception path, end to end, on REAL Sheets. Writes to the TEST BED
 * (whatever CONFIG.SHEET_ID says), never to live.
 *
 * markException is the only write path that has never run outside a mock, and
 * it is the one where a bug costs the most: if it ever stamped Actual, a
 * BLOCKED task would read as FINISHED and the KPI would count it as delivered.
 * The mock says that holds. The mock is also known to diverge from real Sheets
 * here - it stores the apostrophe that safeCell_ adds, while real Sheets treats
 * a leading ' as the plain-text marker and strips it back off on read. So this
 * asserts the property that must be true either way (the reason survived and is
 * not #ERROR!) and PRINTS the raw value, so we find out which behaviour is real
 * instead of assuming.
 *
 * Touches one row - SELFTEST-1 - and removes it again, including on failure.
 */
function t10_testException() {
  var out = [], failures = 0;

  function check(label, actual, expected) {
    var ok = String(actual) === String(expected);
    if (!ok) failures++;
    out.push((ok ? 'PASS  ' : 'FAIL  ') + label +
             (ok ? '' : '\n        expected: ' + expected + '\n        got     : ' + actual));
  }

  var me = Session.getActiveUser().getEmail();
  var doer = resolveDoer_(me);
  if (!doer) throw new Error('You are not on the Doer List: ' + me);

  t3_removeTestTask();                       // never build on a leftover

  var sh = sheet_(CONFIG.MASTER);
  var row = sh.getLastRow() + 1;
  sh.getRange(row, 1, 1, 9).setValues([[
    doer.name, doer.email, doer.dept, SELFTEST_ID, 'D',
    'SELF TEST - exception path', new Date(), '', ''
  ]]);
  SpreadsheetApp.flush();
  out.push('Writing to  : ' + CONFIG.SHEET_ID);
  out.push('Test row    : ' + row);
  out.push('');

  try {
    var target = [{ row: row, taskId: SELFTEST_ID }];

    // A blank reason must be refused, or "Not done" carries no why and the
    // exception is indistinguishable from a shrug.
    check('blank reason is refused', markException(target, '   ').error, 'reason_required');

    // The leading "-" is deliberate: Sheets parses = + - @ as a formula and
    // shows #ERROR!, and doer-typed reasons start with "-" constantly.
    var res = markException(target, '-fridge locked, no key');
    check('markException returns ok', res.ok, true);
    check('nothing was rejected', (res.rejected || []).length, 0);
    check('stamped 0 rows (Actual untouched)', res.stamped, 0);

    SpreadsheetApp.flush();
    var cur = sh.getRange(row, 1, 1, 9).getValues()[0];

    // THE INVARIANT.
    check('Actual left EMPTY (blocked != finished)', cur[C.ACTUAL] === '', true);
    check('Status says Not done', cur[C.STATUS], 'Not done');

    // Still open and still ageing - an exception must not silently drop a task.
    var mine = getMyTasks(doer.email);
    var stillOpen = false;
    ['routine', 'scheduled', 'overdue'].forEach(function (k) {
      (mine[k] || []).forEach(function (it) {
        if (it.taskId === SELFTEST_ID) stillOpen = true;
      });
    });
    (mine.rounds || []).forEach(function (r) {
      r.items.forEach(function (it) { if (it.taskId === SELFTEST_ID) stillOpen = true; });
    });
    check('task is STILL OPEN after the exception', stillOpen, true);

    // Tony owns no other Master rows, so anything above 0 means the exception
    // leaked into the completed tally.
    check('did not count as done today', mine.counts.doneToday, 0);

    // The reason must reach the audit trail legibly.
    var logSh = ss_().getSheetByName(CONFIG.LOG);
    if (!logSh) {
      check('App Log row written', 'no App Log tab exists', 'a logged row');
    } else {
      var last = logSh.getRange(logSh.getLastRow(), 1, 1, 9).getValues()[0];
      var reason = String(last[7]);
      check('log Task ID', last[3], SELFTEST_ID);
      check('log Outcome', last[6], 'Not done');
      check('reason survived', reason.indexOf('fridge locked, no key') !== -1, true);
      check('reason is not a formula error', reason.indexOf('#ERROR') === -1, true);
      out.push('        raw reason cell: [' + reason + ']');
    }

    // Undo is for completions only. It must not resurrect an exception.
    var u = undoDone(target);
    check('undoDone refuses a non-completed row', (u.rejected || []).length, 1);

  } finally {
    t3_removeTestTask();
    out.push('');
    out.push('Test row removed.');
  }

  out.push(failures === 0
    ? 'ALL CHECKS PASSED - markException is safe on real Sheets.'
    : failures + ' CHECK(S) FAILED - do not deploy the exception button yet.');

  Logger.log(out.join('\n'));
  return out.join('\n');
}
