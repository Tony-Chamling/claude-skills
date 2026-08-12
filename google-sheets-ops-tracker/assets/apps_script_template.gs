/**
 * Operations Checklist — automation engine
 * ----------------------------------------------------------------------------
 * Paste this into the Google Sheet:  Extensions -> Apps Script.
 * Then set the project time zone (Project Settings -> Asia/Kolkata), run
 * setupAllTriggers once, and approve the permission prompt.
 *
 * IMPORTANT: the CONFIG below must match your sheet's column layout. The numbers
 * are 1-based column positions. If you move the Status column or add/remove
 * columns in build_tracker.py, update the matching entry here. The defaults
 * match the workbook that scripts/build_tracker.py produces:
 *
 *   Daily      status=6(F)  started=7  completed=8  updated=9
 *   Monthly    status=8(H)  started=9  completed=10 updated=11  deadline=6  overdue=12  penalty=13
 *   Quarterly  status=9(I)  started=10 completed=11 updated=12  deadline=7  overdue=13  penalty=14
 *   Annual     status=9(I)  started=10 completed=11 updated=12  deadline=7  overdue=13  penalty=14
 * ----------------------------------------------------------------------------
 */

var CONFIG = {
  dataStart: 5,            // first data row on every cadence sheet
  resetCell: 'B2',         // where each sheet stamps its last-reset time
  digestEmail: '',         // set this (or fill it in the Settings tab) to get a daily summary
  office: { days: [1,2,3,4,5,6], openHour: 9, closeHour: 19 },  // Mon-Sat 09:00-19:00
  statusOptions: ['Not Started','In Progress','Completed','Blocked','Overdue'],
  logSheet: 'Activity Log',
  logStart: 4,             // first data row on the Activity Log
  // per-cadence column map (1-based). deadline/overdue/penalty omitted where N/A.
  sheets: {
    'Daily':     { status: 6,  started: 7,  completed: 8,  updated: 9 },
    'Monthly':   { status: 8,  started: 9,  completed: 10, updated: 11, deadline: 6,  overdue: 12, penalty: 13 },
    'Quarterly': { status: 9,  started: 10, completed: 11, updated: 12, deadline: 7,  overdue: 13, penalty: 14 },
    'Annual':    { status: 9,  started: 10, completed: 11, updated: 12, deadline: 7,  overdue: 13, penalty: 14 }
  }
};

/* ============================ MENU ======================================== */
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('🛠 Checklist')
    .addItem('Reset TODAY now', 'forceResetDaily')
    .addItem('Reset ALL cadences now', 'forceResetAll')
    .addSeparator()
    .addItem('Mark overdue now', 'markOverdue')
    .addItem('Send digest email now', 'sendDigest')
    .addSeparator()
    .addItem('Install / refresh automation', 'setupAllTriggers')
    .addItem('Pause automation', 'pauseAutomation')
    .addToUi();
}

/* ====================== TRIGGER INSTALLATION ============================== */
function setupAllTriggers() {
  pauseAutomation();  // clear existing so we never stack duplicates
  var ss = SpreadsheetApp.getActive();
  // 1) edit handler -> timestamps + audit log
  ScriptApp.newTrigger('onEditInstalled').forSpreadsheet(ss).onEdit().create();
  // 2) midnight rollover -> daily reset, calendar resets, overdue marking
  ScriptApp.newTrigger('dailyRollover').timeBased().everyDays(1).atHour(0).create();
  // 3) morning digest (only sends if an email is configured)
  ScriptApp.newTrigger('sendDigest').timeBased().everyDays(1).atHour(8).create();
  SpreadsheetApp.getActive().toast('Automation installed. You can close this.', 'Checklist', 5);
}

function pauseAutomation() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
}

/* ====================== DAILY ROLLOVER =================================== */
function dailyRollover() {
  resetDaily();
  var now = new Date();
  var day = now.getDate();
  var month = now.getMonth();            // 0 = Jan
  if (day === 1) resetMonthly();
  if (day === 1 && (month === 0 || month === 3 || month === 6 || month === 9)) resetQuarterly();
  if (day === 1 && month === 0) resetAnnual();
  markOverdue();
}

function resetDaily()     { resetCadence('Daily'); }
function resetMonthly()   { resetCadence('Monthly'); }
function resetQuarterly() { resetCadence('Quarterly'); }
function resetAnnual()    { resetCadence('Annual'); }

/**
 * Clears Status + the three timestamp columns for a cadence, leaving the task
 * definitions and deadlines intact, then stamps the reset time. Status returns
 * to "Not Started" so the dashboard breakdown still sums correctly.
 */
function resetCadence(name) {
  var cfg = CONFIG.sheets[name];
  var sh = SpreadsheetApp.getActive().getSheetByName(name);
  if (!sh || !cfg) return;
  var last = sh.getLastRow();
  if (last < CONFIG.dataStart) { stampReset(sh); return; }
  for (var r = CONFIG.dataStart; r <= last; r++) {
    if (!sh.getRange(r, 1).getValue()) continue;          // skip empty rows (no Task ID)
    sh.getRange(r, cfg.status).setValue('Not Started');   // fresh start for the new period
    sh.getRange(r, cfg.started).clearContent();
    sh.getRange(r, cfg.completed).clearContent();
    sh.getRange(r, cfg.updated).clearContent();
  }
  stampReset(sh);
}

function stampReset(sh) {
  sh.getRange(CONFIG.resetCell).setValue(new Date());
}

/* ====================== OVERDUE MARKING ================================== */
function markOverdue() {
  var ss = SpreadsheetApp.getActive();
  var today = stripTime(new Date());
  Object.keys(CONFIG.sheets).forEach(function (name) {
    var cfg = CONFIG.sheets[name];
    if (!cfg.deadline) return;                 // Daily has no deadline
    var sh = ss.getSheetByName(name);
    if (!sh) return;
    var last = sh.getLastRow();
    for (var r = CONFIG.dataStart; r <= last; r++) {
      if (!sh.getRange(r, 1).getValue()) continue;
      var status = sh.getRange(r, cfg.status).getValue();
      var dl = sh.getRange(r, cfg.deadline).getValue();
      if (status !== 'Completed' && dl instanceof Date && stripTime(dl) < today) {
        if (status !== 'Overdue') sh.getRange(r, cfg.status).setValue('Overdue');
      }
    }
  });
}

/* ====================== EDIT HANDLER (timestamps + log) ================== */
function onEditInstalled(e) {
  if (!e || !e.range) return;
  var sh = e.range.getSheet();
  var name = sh.getName();
  var cfg = CONFIG.sheets[name];
  if (!cfg) return;
  var row = e.range.getRow();
  var col = e.range.getColumn();
  if (col !== cfg.status || row < CONFIG.dataStart) return;

  var now = new Date();
  var val = e.value;                            // new status
  var old = e.oldValue || '';

  if (val === 'In Progress' && !sh.getRange(row, cfg.started).getValue()) {
    sh.getRange(row, cfg.started).setValue(now);
  }
  if (val === 'Completed') {
    if (!sh.getRange(row, cfg.started).getValue()) sh.getRange(row, cfg.started).setValue(now);
    sh.getRange(row, cfg.completed).setValue(now);
  }
  sh.getRange(row, cfg.updated).setValue(now);

  logChange(name, sh.getRange(row, 1).getValue(), 'Status', old, val, now);
}

function logChange(sheetName, taskId, field, oldVal, newVal, when) {
  var log = SpreadsheetApp.getActive().getSheetByName(CONFIG.logSheet);
  if (!log) return;
  var user = '';
  try { user = Session.getActiveUser().getEmail() || ''; } catch (err) {}
  log.appendRow([when, sheetName, taskId, field, oldVal, newVal, user,
                 isWithinOfficeHours(when) ? 'Yes' : 'No']);
}

/* ====================== DAILY EMAIL DIGEST ============================== */
function sendDigest() {
  var email = CONFIG.digestEmail || readSetting('Digest Email');
  if (!email || email.indexOf('@') < 0 || email.indexOf('you@company') === 0) return;
  var ss = SpreadsheetApp.getActive();
  var lines = [], totalOverdue = 0, totalPenalty = 0;
  Object.keys(CONFIG.sheets).forEach(function (name) {
    var cfg = CONFIG.sheets[name];
    var sh = ss.getSheetByName(name);
    if (!sh) return;
    var last = sh.getLastRow(), done = 0, open = 0, over = 0, pen = 0;
    for (var r = CONFIG.dataStart; r <= last; r++) {
      if (!sh.getRange(r, 1).getValue()) continue;
      var s = sh.getRange(r, cfg.status).getValue();
      if (s === 'Completed') done++;
      else if (s === 'Overdue') { over++; if (cfg.penalty) pen += num(sh.getRange(r, cfg.penalty).getValue()); }
      else open++;
    }
    totalOverdue += over; totalPenalty += pen;
    lines.push(name + ': ' + done + ' done, ' + open + ' open, ' + over + ' overdue'
               + (pen ? ' (₹' + pen.toLocaleString('en-IN') + ' at risk)' : ''));
  });
  var subject = '[Checklist] Daily summary — ' + totalOverdue + ' overdue';
  var body = 'Operations checklist summary for ' +
             Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'EEE dd-MMM-yyyy') +
             '\n\n' + lines.join('\n') +
             '\n\nTotal overdue items: ' + totalOverdue +
             '\nTotal penalty at risk: ₹' + totalPenalty.toLocaleString('en-IN') +
             '\n\nOpen the sheet: ' + ss.getUrl();
  MailApp.sendEmail(email, subject, body);
}

/* ====================== MENU ACTIONS ==================================== */
function forceResetDaily() {
  resetDaily();
  SpreadsheetApp.getActive().toast('Daily statuses reset.', 'Checklist', 4);
}
function forceResetAll() {
  var ui = SpreadsheetApp.getUi();
  var resp = ui.alert('Reset ALL cadences?',
    'This clears statuses and timestamps on Daily, Monthly, Quarterly and Annual. '
    + 'Task definitions and deadlines are kept. Continue?', ui.ButtonSet.YES_NO);
  if (resp !== ui.Button.YES) return;
  resetDaily(); resetMonthly(); resetQuarterly(); resetAnnual();
  SpreadsheetApp.getActive().toast('All cadences reset.', 'Checklist', 4);
}

/* ====================== HELPERS ========================================= */
function isWithinOfficeHours(d) {
  var day = d.getDay() === 0 ? 7 : d.getDay();   // 1=Mon .. 7=Sun
  if (CONFIG.office.days.indexOf(day) < 0) return false;
  var h = d.getHours();
  return h >= CONFIG.office.openHour && h < CONFIG.office.closeHour;
}
function stripTime(d) { return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }
function num(v) { return (typeof v === 'number' && !isNaN(v)) ? v : 0; }
function readSetting(label) {
  var sh = SpreadsheetApp.getActive().getSheetByName('Settings');
  if (!sh) return '';
  var values = sh.getDataRange().getValues();
  for (var i = 0; i < values.length; i++) {
    if (String(values[i][0]).trim() === label) return String(values[i][1]).trim();
  }
  return '';
}
