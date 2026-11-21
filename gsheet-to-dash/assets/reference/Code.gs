/**
 * VKSG Checklist — doer app + KPI engine.
 *
 * Replaces two paths.
 *
 *   1. The DOER path. The existing Looker "Mark Done" -> Google Form -> Master
 *      write-back WORKS: 192 submissions, all 174 distinct Task IDs reached the
 *      sheet. What fails is FEEDBACK. Looker's Sheets connector has a hard
 *      15-minute minimum cache, so the row does not disappear after submitting
 *      and people submit again: 15 Task IDs sent more than once, 18 repeat
 *      clicks, 14 of them within 15 minutes of the previous, median gap 1.9 min
 *      (Task 3.0 was sent four times). 9.4% of all clicks are wasted re-clicks.
 *      This app repaints in ~2ms instead. You cannot tune 15 minutes away -
 *      the fix is to keep a BI tool off the write path.
 *
 *   2. The KPI path. Seven per-person MIS sheets, each with its own IMPORTRANGE
 *      over a DATA tab that is truncated to 1000 of 12,265 rows, each carrying
 *      the same scoring defects. Replaced by computeScores() below.
 *
 * Deploy: Execute as ME, Access = anyone in example.com.
 * Doers need NO access to the spreadsheet.
 */

// ---------------------------------------------------------------- CONFIG ----

var CONFIG = Object.freeze({
  // TEST BED - a full copy of the live sheet WITH its real completion data,
  // made 2026-09-04. Safe to break. Change this one line to go live.
  //   live sheet : LIVE_SHEET_ID_HERE
  //   old sandbox: OLD_SANDBOX_SHEET_ID_HERE
  //                (a copy of the OLDER original - almost no completions, so
  //                 every score reads 0/Red. Do not test KPI work against it.)
  SHEET_ID: 'TEST_BED_SHEET_ID_HERE',
  MASTER: 'Master',
  DOERS: 'Doer List',
  LOG: 'App Log',
  SCORES: 'Scores Computed',
  FEED: 'MIS Feed',
  TZ: 'Asia/Kolkata',
  // A task counts as a "round" stop when its name ends in " - <Location>".
  ROUND_RE: /\s[-\u2013]\s*(Office|Home|School)\s*$/i,   // – = en dash, escaped: a raw glyph here would break if the file is re-encoded
  // RAG bands on % done (up-is-good).
  RAG: Object.freeze({ green: 90, amber: 70 }),
  LOCK_WAIT_MS: 20000
});

// Master column indexes (0-based) — must match the FMS template's layout.
var C = Object.freeze({
  DOER: 0, EMAIL: 1, DEPT: 2, TASKID: 3, FREQ: 4,
  TASK: 5, PLANNED: 6, ACTUAL: 7, STATUS: 8
});

var DAILY_FREQ = 'D';

// ------------------------------------------------------------- UTILITIES ----

/**
 * Google Sheets parses any cell starting with = + - @ as a formula, which shows
 * #ERROR! . Doer-typed exception reasons hit this constantly ("-fridge locked").
 * Prefixing an apostrophe forces literal text.
 */
function safeCell_(v) {
  if (v === null || v === undefined) return '';
  var s = String(v);
  if (s.length && '=+-@'.indexOf(s.charAt(0)) !== -1) return "'" + s;
  return s;
}

/**
 * A row NUMBER is not a safe address. The generator or an admin can insert a
 * row above the one the client cached, and then that number points at a
 * different task — the doer taps TASK-A and TASK-URGENT gets marked done, while
 * TASK-A stays open and invisible. So every write target carries its Task ID
 * and the pair must still agree when re-read under the lock.
 */
function parseTarget_(x) {
  if (!x || typeof x !== 'object') return null;
  // Number() happily coerces [74] -> 74 and "0x4A" -> 74, and lets 74.9 through
  // as-is. The Task-ID re-check makes none of those exploitable, but what
  // getRange(74.9, ...) does in real Apps Script is untested and unknowable from
  // here - so reject rather than find out in production.
  var raw = x.row;
  if (typeof raw !== 'number' && typeof raw !== 'string') return null;
  if (typeof raw === 'string' && !/^\d+$/.test(raw.trim())) return null;

  var row = Number(raw);
  if (!isFinite(row) || row !== Math.floor(row) || row < 2) return null;

  var id = String(x.taskId === undefined || x.taskId === null ? '' : x.taskId).trim();
  if (!id) return null;

  return { row: row, taskId: id };
}

/**
 * Every write path needs the same lock dance. Duplicating
 * try/waitLock/catch/finally at each call site is one more chance to forget the
 * finally and strand the lock for 20s. Adapted from Tony's V8 proposal.
 */
function withLock_(action) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(CONFIG.LOCK_WAIT_MS);
  } catch (e) {
    return { ok: false, error: 'busy' };
  }
  try {
    return action();
  } finally {
    lock.releaseLock();
  }
}

function ss_() { return SpreadsheetApp.openById(CONFIG.SHEET_ID); }

function sheet_(name) {
  var sh = ss_().getSheetByName(name);
  if (!sh) throw new Error('Missing tab: ' + name);
  return sh;
}

/** Midnight, in the sheet's timezone, as a Date. */
function dayStart_(d) {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

function sameDay_(a, b) {
  return a instanceof Date && b instanceof Date &&
         a.getFullYear() === b.getFullYear() &&
         a.getMonth() === b.getMonth() &&
         a.getDate() === b.getDate();
}

/**
 * Monday 00:00 of the week containing d.
 * The live MIS uses  Col1 > Monday  (strict), which silently drops every
 * Monday-planned row: 2,149 of 12,265 rows, 18% of the live checklist.
 */
function weekStart_(d) {
  var x = dayStart_(d);
  var dow = x.getDay();            // 0=Sun .. 6=Sat
  var back = (dow === 0) ? 6 : dow - 1;
  x.setDate(x.getDate() - back);
  return x;
}

function fmtDate_(d) {
  return Utilities.formatDate(d, CONFIG.TZ, 'yyyy-MM-dd');
}

// ------------------------------------------------------------- READ PATH ----

/**
 * Read only the rows that actually hold tasks.
 *
 * getLastRow() returns the furthest row with ANYTHING in it, in ANY column. On
 * the live sheet that is row 50,500 while only 12,266 carry task data - so a
 * plain getLastRow() read pulled 454,500 cells to use 110,394 of them. 76%
 * waste on every page load, and the reason computeScores took 33 seconds.
 *
 * Bounding by the Task ID column costs one extra single-column scan, which is
 * a ninth of the nine-column read it saves. Net ~65% fewer cells.
 */
function readMaster_(sheetId) {
  var sh = sheetId ? bookSheet_(sheetId, CONFIG.MASTER) : sheet_(CONFIG.MASTER);
  var reported = sh.getLastRow();
  if (reported < 2) return [];

  var last = lastTaskRow_(sh, reported);
  if (last < 2) return [];
  return sh.getRange(2, 1, last - 1, 9).getValues();
}

/** Furthest row carrying a Task ID, scanning back from `upTo`. */
function lastTaskRow_(sh, upTo) {
  var ids = sh.getRange(2, C.TASKID + 1, upTo - 1, 1).getValues();
  for (var i = ids.length - 1; i >= 0; i--) {
    if (String(ids[i][0]).trim() !== '') return i + 2;
  }
  return 1;
}

function bookSheet_(sheetId, name) {
  var sh = SpreadsheetApp.openById(sheetId).getSheetByName(name);
  if (!sh) throw new Error('Missing tab "' + name + '" in ' + sheetId);
  return sh;
}

function resolveDoer_(email) {
  if (!email) return null;
  var target = String(email).trim().toLowerCase();
  var rows = sheet_(CONFIG.DOERS).getDataRange().getValues();
  for (var i = 1; i < rows.length; i++) {
    var e = String(rows[i][2] || '').trim().toLowerCase();
    if (e && e === target) {
      return { name: String(rows[i][0]).trim(), dept: String(rows[i][1]).trim(), email: target };
    }
  }
  return null;
}

/** Split a doer's open rows for a day into routine / rounds / scheduled. */
function groupTasks_(items) {
  var routine = [], scheduled = [], roundMap = {};

  items.forEach(function (it) {
    var m = CONFIG.ROUND_RE.exec(it.task);
    if (m) {
      var loc = m[1].charAt(0).toUpperCase() + m[1].slice(1).toLowerCase();
      if (!roundMap[loc]) roundMap[loc] = [];
      roundMap[loc].push(it);
    } else if (it.freq === DAILY_FREQ) {
      routine.push(it);
    } else {
      scheduled.push(it);
    }
  });

  // A "round" needs at least two stops; a lone one is just another task.
  var rounds = [];
  Object.keys(roundMap).sort().forEach(function (loc) {
    if (roundMap[loc].length >= 2) {
      rounds.push({ location: loc, items: roundMap[loc] });
    } else {
      roundMap[loc].forEach(function (it) {
        (it.freq === DAILY_FREQ ? routine : scheduled).push(it);
      });
    }
  });

  return { routine: routine, rounds: rounds, scheduled: scheduled };
}

/** Everything the phone screen needs, in one call. */
function getMyTasks(emailOverride) {
  var email = emailOverride || Session.getActiveUser().getEmail();
  var doer = resolveDoer_(email);
  if (!doer) {
    return { ok: false, error: 'not_a_doer', email: email };
  }

  var today = dayStart_(new Date());
  var rows = readMaster_();
  var open = [], overdue = [], doneToday = 0;

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    // Match on EMAIL, never on name. The Doer List already says "Legal
    // Executive" while all 945 of that person's Master rows still say "Lega
    // Executive" — a name join would show them an empty screen. Emails have
    // not drifted; display names have.
    if (String(r[C.EMAIL]).trim().toLowerCase() !== doer.email) continue;
    var pl = r[C.PLANNED];
    if (!(pl instanceof Date)) continue;

    if (r[C.ACTUAL]) {
      // Drives the progress bar: "8 of 11 done" needs the done half too.
      if (r[C.ACTUAL] instanceof Date && sameDay_(dayStart_(r[C.ACTUAL]), today)) doneToday++;
      continue;
    }

    var item = {
      row: i + 2,                                    // 1-based sheet row
      taskId: String(r[C.TASKID]),
      task: String(r[C.TASK]),
      freq: String(r[C.FREQ]).trim(),
      planned: fmtDate_(pl)
    };

    if (sameDay_(dayStart_(pl), today)) open.push(item);
    else if (dayStart_(pl) < today) overdue.push(item);
  }

  overdue.sort(function (a, b) { return a.planned < b.planned ? -1 : 1; });

  var g = groupTasks_(open);
  return {
    ok: true,
    doer: doer.name,
    dept: doer.dept,
    date: fmtDate_(today),
    routine: g.routine,
    rounds: g.rounds,
    scheduled: g.scheduled,
    overdue: overdue,
    doneToday: doneToday,
    counts: {
      today: open.length,
      overdue: overdue.length,
      doneToday: doneToday
    }
  };
}

// ------------------------------------------------------------ WRITE PATH ----

/**
 * Script-made edits NEVER re-enter an installable onEdit trigger. Writing the
 * Actual cell alone would leave Status untouched and nothing logged — this
 * exact bug hit the Daily Accounting Checklist on 2026-08-20. So every write
 * stamps Actual AND Status AND the log, here, synchronously.
 */
function markDone(taskRows, emailOverride) {
  return writeRows_(taskRows, 'Done', '', emailOverride);
}

function markException(taskRows, reason, emailOverride) {
  if (!reason || !String(reason).trim()) {
    return { ok: false, error: 'reason_required' };
  }
  return writeRows_(taskRows, 'Not done', String(reason).trim(), emailOverride);
}

/**
 * Doers have NO access to the spreadsheet, so a mis-tap is otherwise
 * unfixable by the person who made it. Undo is limited to rows this doer
 * completed TODAY — enough to fix a fat finger, not enough to rewrite history.
 */
function undoDone(taskRows, emailOverride) {
  var email = emailOverride || Session.getActiveUser().getEmail();
  var doer = resolveDoer_(email);
  if (!doer) return { ok: false, error: 'not_a_doer' };
  if (!taskRows || !taskRows.length) return { ok: false, error: 'nothing_selected' };

  return withLock_(function () {
    var sh = sheet_(CONFIG.MASTER);
    var today = dayStart_(new Date());
    var cleared = 0, logged = [], rejected = [];

    for (var i = 0; i < taskRows.length; i++) {
      var t = parseTarget_(taskRows[i]);
      if (!t) { rejected.push(taskRows[i]); continue; }
      var rowNum = t.row;
      var cur = sh.getRange(rowNum, 1, 1, 9).getValues()[0];

      if (String(cur[C.EMAIL]).trim().toLowerCase() !== doer.email) { rejected.push(rowNum); continue; }
      if (String(cur[C.TASKID]).trim() !== t.taskId) { rejected.push(rowNum); continue; }
      var ac = cur[C.ACTUAL];
      if (!(ac instanceof Date)) { rejected.push(rowNum); continue; }
      if (!sameDay_(dayStart_(ac), today)) { rejected.push(rowNum); continue; }

      sh.getRange(rowNum, C.ACTUAL + 1, 1, 2).setValues([['', '']]);
      cleared++;
      logged.push([new Date(), doer.name, doer.email, safeCell_(cur[C.TASKID]),
                   safeCell_(cur[C.TASK]), fmtDate_(cur[C.PLANNED]),
                   'Undone', '', 'app']);
    }

    if (logged.length) appendLog_(logged);
    return { ok: true, cleared: cleared, rejected: rejected };
  });
}

function writeRows_(taskRows, outcome, reason, emailOverride) {
  var email = emailOverride || Session.getActiveUser().getEmail();
  var doer = resolveDoer_(email);
  if (!doer) return { ok: false, error: 'not_a_doer' };
  if (!taskRows || !taskRows.length) return { ok: false, error: 'nothing_selected' };

  return withLock_(function () {
    var sh = sheet_(CONFIG.MASTER);
    var now = new Date();
    var today = dayStart_(now);
    var stamped = 0, logged = [], rejected = [];

    for (var i = 0; i < taskRows.length; i++) {
      var t = parseTarget_(taskRows[i]);
      if (!t) { rejected.push(taskRows[i]); continue; }
      var rowNum = t.row;

      // Re-read under the lock. A row number alone is not enough — the row may
      // have shifted since the client read it, so the Task ID must still match.
      var cur = sh.getRange(rowNum, 1, 1, 9).getValues()[0];
      if (String(cur[C.EMAIL]).trim().toLowerCase() !== doer.email) { rejected.push(rowNum); continue; }
      if (String(cur[C.TASKID]).trim() !== t.taskId) { rejected.push(rowNum); continue; }
      if (cur[C.ACTUAL]) { rejected.push(rowNum); continue; }   // already done

      // Never let work be completed before it is due. getMyTasks hides future
      // rows, but google.script.run is callable from any doer's browser
      // console, so the UI is not a gate — this is. Pre-clearing future tasks
      // is exactly the "% done" gaming this rewrite exists to remove.
      var pl = cur[C.PLANNED];
      if (!(pl instanceof Date) || dayStart_(pl) > today) { rejected.push(rowNum); continue; }

      if (outcome === 'Done') {
        // Write narrowly: two cells, never the whole row. A whole-row write is
        // how a colleague's concurrent edit silently disappears.
        sh.getRange(rowNum, C.ACTUAL + 1, 1, 2).setValues([[now, 'Done']]);
        stamped++;
      } else {
        // Exceptions do NOT stamp Actual — an unfinished task must stay open
        // and keep ageing, or the KPI would count it as delivered.
        sh.getRange(rowNum, C.STATUS + 1).setValue('Not done');
      }

      logged.push([
        now, doer.name, doer.email, safeCell_(cur[C.TASKID]),
        safeCell_(cur[C.TASK]), fmtDate_(cur[C.PLANNED]),
        outcome, safeCell_(reason), 'app'
      ]);
    }

    if (logged.length) appendLog_(logged);

    return {
      ok: true, outcome: outcome, stamped: stamped,
      logged: logged.length, rejected: rejected
    };
  });
}

function appendLog_(rows) {
  var s = ss_();
  var sh = s.getSheetByName(CONFIG.LOG);
  if (!sh) {
    sh = s.insertSheet(CONFIG.LOG);
    sh.appendRow(['When', 'Doer', 'Email', 'Task ID', 'Task',
                  'Planned', 'Outcome', 'Reason', 'Source']);
    sh.setFrozenRows(1);
  }
  // Append-only. Concurrent appends never collide; this is also the audit trail.
  sh.getRange(sh.getLastRow() + 1, 1, rows.length, rows[0].length).setValues(rows);
}

// ------------------------------------------------------------ KPI ENGINE ----

/**
 * Scores every doer for a week in ONE pass, replacing seven per-person sheets
 * that each ran their own IMPORTRANGE + QUERY.
 *
 * Four defects fixed against the live MIS:
 *   1. Window was  Col1 > Mon AND Col1 < nextMon  (both strict) => Tue-Sun.
 *      2,149 of 12,265 rows are Monday-planned. Now [Mon, nextMon).
 *   2. On-time rate divided by COMPLETED, so doing less scored better.
 *      Industry standard (OTD) divides by TOTAL PLANNED. Now it does.
 *   3. Actual < weekEnd meant late work never landed anywhere, ever. Now a task
 *      is scored in the week it was PLANNED, whenever it was finished.
 *   4. "-50" on a KPI named "% work not done"; #DIV/0! at zero planned.
 *      Now % done, 0..100, up-is-good, zero-planned => 100.
 */
function scoreWeek_(rows, weekMonday) {
  var from = dayStart_(weekMonday);
  var to = new Date(from.getTime()); to.setDate(to.getDate() + 7);
  var acc = {};

  // Bucket by EMAIL, label with the name. Grouping by name would split one
  // person into two the moment a spelling is corrected — which has already
  // happened once here ("Lega" -> "Legal" Executive).
  function bucket(email, name) {
    if (!acc[email]) {
      acc[email] = { doer: name, email: email, planned: 0, done: 0, onTime: 0, late: 0, open: 0 };
    }
    return acc[email];
  }

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var pl = r[C.PLANNED];
    if (!(pl instanceof Date)) continue;
    var p = dayStart_(pl);
    if (!(p >= from && p < to)) continue;            // FIX 1: Monday included

    var b = bucket(String(r[C.EMAIL]).trim().toLowerCase(), String(r[C.DOER]).trim());
    b.planned++;

    var ac = r[C.ACTUAL];
    if (ac instanceof Date) {                        // FIX 3: no ceiling on Actual
      b.done++;
      if (dayStart_(ac) <= p) b.onTime++; else b.late++;
    } else {
      b.open++;
    }
  }

  return Object.keys(acc).sort().map(function (k) {
    var b = acc[k];
    // FIX 4: zero planned is a defined 100, never #DIV/0!
    var doneRate  = b.planned ? round2_(b.done   / b.planned * 100) : 100;
    // FIX 2: denominator is PLANNED, not DONE
    var onTimeRate = b.planned ? round2_(b.onTime / b.planned * 100) : 100;
    return {
      doer: b.doer, weekStart: fmtDate_(from),
      planned: b.planned, done: b.done, onTime: b.onTime,
      late: b.late, open: b.open,
      doneRate: doneRate, onTimeRate: onTimeRate,
      // RAG on the WORSE of the two rates. There are two KRAs - work done, and
      // work done on time - so a single light that watched only completion made
      // "everything done, all of it late" look identical to a clean week. Real
      // case from the live sheet, week of 2026-08-17: Vivek 6/6 done, 0 on
      // time, and it scored Green.
      rag: rag_(Math.min(doneRate, onTimeRate))
    };
  });
}

function round2_(n) { return Math.round(n * 100) / 100; }

function rag_(pct) {
  if (pct >= CONFIG.RAG.green) return 'Green';
  if (pct >= CONFIG.RAG.amber) return 'Amber';
  return 'Red';
}

/**
 * Writes plain VALUES — no formulas, no IMPORTRANGE, nothing to go stale.
 *
 * `sourceSheetId` scores a DIFFERENT workbook and writes the Scores tab there,
 * without repointing CONFIG.SHEET_ID (which would also aim the doer app at it).
 * This is safe in a way the doer app is not: computeScores only ever READS
 * Master and only ever writes its own tab. It is the intended way to score the
 * live sheet while the app itself still runs against the sandbox.
 *
 *   computeScores(8)                    // whatever CONFIG.SHEET_ID points at
 *   computeScores(8, 'LIVE_SHEET_ID_HERE')      // score the live sheet, app untouched
 */
function computeScores(weeksBack, sourceSheetId) {
  var n = weeksBack || 8;
  var rows = readMaster_(sourceSheetId);
  var out = [['Doer', 'Week Start', 'Planned', 'Done', 'On Time', 'Late',
              'Still Open', '% Done', '% On Time', 'RAG']];

  var cursor = weekStart_(new Date());
  for (var w = 0; w < n; w++) {
    scoreWeek_(rows, cursor).forEach(function (s) {
      out.push([s.doer, s.weekStart, s.planned, s.done, s.onTime,
                s.late, s.open, s.doneRate, s.onTimeRate, s.rag]);
    });
    cursor = new Date(cursor.getTime());
    cursor.setDate(cursor.getDate() - 7);
  }

  // The Scores tab belongs beside the data it scores, so Looker reads both
  // from one workbook.
  var s = sourceSheetId ? SpreadsheetApp.openById(sourceSheetId) : ss_();
  var sh = s.getSheetByName(CONFIG.SCORES);
  if (!sh) sh = s.insertSheet(CONFIG.SCORES);
  sh.clear();
  sh.getRange(1, 1, out.length, out[0].length).setValues(out);
  sh.setFrozenRows(1);
  return {
    ok: true, rows: out.length - 1, weeks: n,
    sheetId: sourceSheetId || CONFIG.SHEET_ID
  };
}

/**
 * Writes a Planned / Actual / Owner feed - the three columns the MIS sheets
 * IMPORTRANGE - as PLAIN VALUES, with the grid grown to fit.
 *
 * This replaces the live `DATA` tab, whose formula `=Master!G1:G12266` spills
 * into a 1000-row grid and therefore delivers 999 of 12,265 rows. Every MIS
 * number is currently computed from that 8.1% slice.
 *
 * mode:
 *   'all'          every row - what the MIS needs, because it derives
 *                  "Current Week Planned" from count(Col1) over this feed.
 *   'done+overdue' completions PLUS anything past its due date and still open.
 *                  Everything that has happened or should have; drops the
 *                  ~10,000 future rows the generator wrote out to 2033.
 *   'overdue'      open and past due only.
 *   'done'         completions only.
 *
 * CAVEAT for anything but 'all': the CURRENT week is understated, because a
 * task planned later this week and not yet done is neither complete nor past
 * due, so it is excluded - and the MIS would not count it as planned.
 */
function writeMisFeed(mode, targetTab, sourceSheetId) {
  var m = mode || 'all';
  var rows = readMaster_(sourceSheetId);
  var today = dayStart_(new Date());
  var out = [['Planned', 'Actual', 'Owner']];
  var skipped = 0;

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var pl = r[C.PLANNED];
    if (!(pl instanceof Date)) { skipped++; continue; }
    var ac = r[C.ACTUAL];
    var isDone = (ac instanceof Date);
    var isPastDue = !isDone && dayStart_(pl) < today;

    if (m === 'done' && !isDone) continue;
    if (m === 'overdue' && !isPastDue) continue;
    if (m === 'done+overdue' && !(isDone || isPastDue)) continue;
    // Owner is the NAME, not the email, because the MIS filters on
    // Col3='Suvendu Mukherjee'. That join is fragile - "Lega" vs "Legal"
    // Executive already drifted once - but changing it would break the MIS.
    out.push([pl, (ac instanceof Date) ? ac : '', String(r[C.DOER]).trim()]);
  }

  var s = sourceSheetId ? SpreadsheetApp.openById(sourceSheetId) : ss_();
  var name = targetTab || CONFIG.FEED;
  var sh = s.getSheetByName(name);
  if (!sh) sh = s.insertSheet(name);

  // The whole point of this function. A new sheet is 1000 rows tall; writing
  // 12,266 into it without growing the grid is the exact defect being fixed.
  var need = out.length + 50;
  if (sh.getMaxRows() < need) sh.insertRowsAfter(sh.getMaxRows(), need - sh.getMaxRows());
  sh.clear();
  sh.getRange(1, 1, out.length, 3).setValues(out);
  sh.setFrozenRows(1);

  // Assert rather than assume: read the grid back and confirm nothing was cut.
  var landed = sh.getLastRow() - 1;
  if (landed !== out.length - 1) {
    throw new Error('Feed truncated: wrote ' + (out.length - 1) + ' rows but ' +
                    landed + ' landed in "' + name + '".');
  }

  return {
    ok: true, tab: name, rows: landed, mode: m,
    skippedNoPlannedDate: skipped,
    sheetId: sourceSheetId || CONFIG.SHEET_ID
  };
}

/**
 * Timezone is this app's one invisible dependency. dayStart_ / sameDay_ /
 * weekStart_ use native Date field accessors, which resolve in the APPS SCRIPT
 * PROJECT's timezone — not CONFIG.TZ, which only feeds Utilities.formatDate.
 * If the project is not Asia/Kolkata, every "today", every "overdue" and the
 * Monday week-start shift by the offset, silently, for every doer, all day.
 * Run this once before go-live. It asserts; it does not assume.
 */
function checkSetup() {
  var tz = Session.getScriptTimeZone();
  var ok = (tz === CONFIG.TZ);
  var out = {
    ok: ok,
    scriptTimeZone: tz,
    expected: CONFIG.TZ,
    message: ok
      ? 'Timezone OK (' + tz + ').'
      : 'TIMEZONE MISMATCH: project is ' + tz + ', expected ' + CONFIG.TZ +
        '. Fix in Project Settings BEFORE go-live or every date boundary is wrong.'
  };
  Logger.log(out.message);
  return out;
}

/** Point Looker at the Scores Computed tab and run this nightly. */
function installTriggers() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'computeScores') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('computeScores').timeBased().everyHours(1).create();
  return 'computeScores now runs hourly.';
}

// --------------------------------------------------------------- WEB APP ----

function doGet() {
  return HtmlService.createTemplateFromFile('App')
    .evaluate()
    .setTitle('VKSG Checklist')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

function include(f) { return HtmlService.createHtmlOutputFromFile(f).getContent(); }
