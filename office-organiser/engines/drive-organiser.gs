/**
 * ============================================================
 *  OFFICE ORGANISER - GOOGLE DRIVE ENGINE
 * ============================================================
 *
 *  Four entry points, run in this order. Pick them from the
 *  dropdown next to the Run button.
 *
 *    1. runInventory()   READ-ONLY. Scans the tree, writes a report
 *                        Sheet with an editable Plan tab. Touches
 *                        nothing in the source folder.
 *    2. (you review the Plan tab and type YES on rows you want)
 *    3. applyPlan()      Executes ONLY rows marked YES. Writes an
 *                        Undo Log tab as it goes.
 *    4. undoLastRun()    Reverses everything applyPlan did, newest
 *                        action first.
 *
 *  cancelRun() clears a stuck run. Nothing is ever deleted or
 *  trashed by this script - the strongest action is REVIEW, which
 *  moves a file into a "Review" folder you can empty yourself.
 *
 *  SETUP
 *    script.google.com -> New project -> paste this file -> Save
 *    Left sidebar -> Services -> + -> Drive API -> Add
 *      (gives us md5Checksum, which is how duplicates are detected
 *       properly instead of guessed from name and size)
 *    Set ROOT_FOLDER_ID below -> Run -> runInventory -> Authorise
 *
 *  It resumes itself. Apps Script stops scripts at 6 minutes; this
 *  saves its place at 5 and re-triggers a minute later until done.
 *
 * ============================================================
 */

// -- CONFIGURATION -------------------------------------------
var ROOT_FOLDER_ID = "PASTE_FOLDER_ID_HERE";  // from /folders/<ID> in the URL
var REPORT_NAME    = "Organiser Report";
var REVIEW_FOLDER  = "Review";
var TIME_LIMIT_MS  = 300000;   // 5 min; hard cap is 6
var FLUSH_EVERY    = 300;
// -- END CONFIGURATION ---------------------------------------

var PROPS = PropertiesService.getScriptProperties();

var INV_COLS  = ["Path", "Name", "Kind", "Ext", "Size (bytes)", "Created",
                 "Modified", "Owner", "MD5", "Depth", "File ID", "Link"];
var PLAN_COLS = ["Action", "Approve", "Name", "Current path", "Proposed path",
                 "Reason", "File ID"];
var UNDO_COLS = ["Timestamp", "Action", "File ID", "From parent", "To parent",
                 "Old name", "New name"];

var JUNK = ["thumbs.db", "desktop.ini", ".ds_store"];


// ============================================================
//  PHASE 1-3: INVENTORY AND PLAN  (read-only)
// ============================================================

function runInventory() {
  if (ROOT_FOLDER_ID === "PASTE_FOLDER_ID_HERE") {
    throw new Error("Set ROOT_FOLDER_ID at the top of the script first.");
  }
  var started = Date.now();
  var ss = openOrCreateReport_();

  if (!PROPS.getProperty("PHASE")) startFreshWalk_(ss);

  if (PROPS.getProperty("PHASE") === "WALK") {
    if (!walk_(ss, started)) {
      scheduleResume_();
      Logger.log("Paused at 5 minutes. Resuming in ~1 minute - leave it running.");
      return;
    }
    PROPS.setProperty("PHASE", "ANALYSE");
  }

  analyse_(ss);
  clearResumeTriggers_();
  PROPS.deleteProperty("PHASE");
  PROPS.deleteProperty("CURSOR");

  Logger.log("=== INVENTORY DONE - nothing was changed ===");
  Logger.log("Report: " + ss.getUrl());
  Logger.log("Next: open the Plan tab, type YES in the Approve column on the");
  Logger.log("rows you want, then run applyPlan.");
}


function openOrCreateReport_() {
  var id = PROPS.getProperty("REPORT_ID");
  if (id) {
    try { return SpreadsheetApp.openById(id); } catch (e) { /* recreate */ }
  }
  var ss = SpreadsheetApp.create(REPORT_NAME + " - " + stamp_());
  PROPS.setProperty("REPORT_ID", ss.getId());
  Logger.log("Report created: " + ss.getUrl());
  return ss;
}


function startFreshWalk_(ss) {
  var root;
  try {
    root = Drive.Files.get(ROOT_FOLDER_ID, { fields: "id,name,mimeType" });
  } catch (e) {
    throw new Error("Cannot open ROOT_FOLDER_ID - check the ID and that you " +
                    "still have access. " + e);
  }

  var inv = resetSheet_(ss, "Inventory");
  inv.getRange(1, 1, 1, INV_COLS.length).setValues([INV_COLS]).setFontWeight("bold");
  inv.setFrozenRows(1);

  var q = resetSheet_(ss, "_Queue");
  q.getRange(1, 1, 1, 2).setValues([[ROOT_FOLDER_ID, root.name]]);
  q.hideSheet();

  PROPS.setProperty("PHASE", "WALK");
  PROPS.setProperty("CURSOR", "1");
  Logger.log("Scanning: " + root.name);
}


/** Breadth-first walk. Returns false if it ran out of time. */
function walk_(ss, started) {
  var inv    = ss.getSheetByName("Inventory");
  var queue  = ss.getSheetByName("_Queue");
  var cursor = Number(PROPS.getProperty("CURSOR"));
  var buffer = [];

  while (cursor <= queue.getLastRow()) {
    if (Date.now() - started > TIME_LIMIT_MS) {
      flush_(inv, buffer, INV_COLS.length);
      PROPS.setProperty("CURSOR", String(cursor));
      return false;
    }

    var row   = queue.getRange(cursor, 1, 1, 2).getValues()[0];
    var fid   = row[0];
    var fpath = row[1];
    var depth = fpath.split("/").length;
    var token = null;

    do {
      var res;
      try {
        // One list call per folder returns size AND md5 - never loop
        // per-file getters, that is what blows the execution limit.
        res = Drive.Files.list({
          q: "'" + fid + "' in parents and trashed = false",
          fields: "nextPageToken, files(id,name,mimeType,size,md5Checksum," +
                  "createdTime,modifiedTime,fileExtension,owners(emailAddress))",
          pageSize: 1000,
          pageToken: token
        });
      } catch (e) {
        Logger.log("Could not read " + fpath + ": " + e);
        break;
      }

      (res.files || []).forEach(function (f) {
        var isFolder = f.mimeType === "application/vnd.google-apps.folder";
        var isCut    = f.mimeType === "application/vnd.google-apps.shortcut";
        if (isCut) return;                       // shortcuts are pointers, skip
        var path = fpath + "/" + f.name;

        buffer.push([
          path, f.name, isFolder ? "Folder" : "File", f.fileExtension || "",
          f.size ? Number(f.size) : "", f.createdTime || "", f.modifiedTime || "",
          (f.owners && f.owners[0]) ? f.owners[0].emailAddress : "",
          f.md5Checksum || "", depth + 1, f.id,
          isFolder ? "https://drive.google.com/drive/folders/" + f.id
                   : "https://drive.google.com/file/d/" + f.id + "/view"
        ]);

        if (isFolder) queue.appendRow([f.id, path]);
      });
      token = res.nextPageToken;
    } while (token);

    if (buffer.length >= FLUSH_EVERY) { flush_(inv, buffer, INV_COLS.length); buffer = []; }
    cursor++;
  }

  flush_(inv, buffer, INV_COLS.length);
  PROPS.setProperty("CURSOR", String(cursor));
  return true;
}


function analyse_(ss) {
  var inv  = ss.getSheetByName("Inventory");
  var last = inv.getLastRow();
  if (last < 2) { Logger.log("Nothing found."); return; }

  var rows    = inv.getRange(2, 1, last - 1, INV_COLS.length).getValues();
  var files   = rows.filter(function (r) { return r[2] === "File"; });
  var folders = rows.filter(function (r) { return r[2] === "Folder"; });
  var plan    = [];

  buildDuplicates_(ss, files, plan);
  buildVersions_(ss, files);
  buildZipVsFolder_(ss, files, folders, plan);
  buildNameVariants_(ss, folders);
  buildJunk_(files, plan);
  buildLoose_(ss, files, folders);
  buildDateWarning_(ss, files);
  writePlan_(ss, plan);
  buildSummary_(ss, files, folders, plan);

  ss.setActiveSheet(ss.getSheetByName("Summary"));
  ss.moveActiveSheet(1);
}


/** Byte-identical files. Keep the oldest, propose the rest for Review. */
function buildDuplicates_(ss, files, plan) {
  var groups = {};
  files.forEach(function (r) {
    if (!r[8]) return;                          // Google-native: no md5, skip
    (groups[r[8]] = groups[r[8]] || []).push(r);
  });

  var out = [["MD5", "Name", "Size", "Copies", "Verdict", "Path", "Created", "Owner", "Link"]];
  Object.keys(groups).forEach(function (md5) {
    var g = groups[md5];
    if (g.length < 2) return;
    g.sort(function (a, b) { return String(a[5]).localeCompare(String(b[5])); });
    g.forEach(function (r, i) {
      out.push([md5, r[1], r[4], g.length,
                i === 0 ? "KEEP (oldest)" : "EXTRA copy", r[0], r[5], r[7], r[11]]);
      if (i > 0) {
        plan.push(["REVIEW", "", r[1], r[0], REVIEW_FOLDER + "/" + r[1],
                   "Byte-identical copy of " + g[0][0] + " (same MD5). That one is older, so it is the original.",
                   r[10]]);
      }
    });
  });
  writeTab_(ss, "Duplicates", out,
    "Byte-identical files. The oldest copy of each is marked KEEP; the extras are " +
    "proposed for Review in the Plan tab. Nothing here is deleted.");
}


/** Same name, different content = versions. Never auto-resolve these. */
function buildVersions_(ss, files) {
  var byName = {};
  files.forEach(function (r) {
    var k = String(r[1]).toLowerCase().trim();
    (byName[k] = byName[k] || []).push(r);
  });

  var out = [["Name", "Distinct versions", "Size", "Modified", "Path", "Owner", "Link"]];
  Object.keys(byName).forEach(function (k) {
    var g = byName[k];
    if (g.length < 2) return;
    var seen = {};
    // A differing SIZE is proof of differing content on its own. Keying on the
    // hash alone misses every pair where one side carries no md5 - Google-native
    // files, and the occasional binary Drive never checksummed.
    g.forEach(function (r) { seen[(r[8] || ("nomd5:" + r[10])) + "|" + r[4]] = true; });
    if (Object.keys(seen).length < 2) return;   // identical -> already in Duplicates
    g.forEach(function (r) { out.push([r[1], Object.keys(seen).length, r[4], r[6], r[0], r[7], r[11]]); });
  });
  writeTab_(ss, "Versions", out,
    "WARNING - same filename, DIFFERENT contents. These are drafts or revisions of " +
    "the same document, not duplicates. Deliberately not added to the Plan: open " +
    "them and decide yourself which to keep.");
}


/** A .zip sitting beside an already-extracted folder of the same name. */
function buildZipVsFolder_(ss, files, folders, plan) {
  var keys = {};
  folders.forEach(function (r) {
    var k = normalise_(r[1]);
    (keys[k] = keys[k] || []).push(r);
  });

  var out = [["Zip file", "Zip size", "Zip path", "Matching folder", "Folder path", "Link"]];
  files.forEach(function (r) {
    if (String(r[3]).toLowerCase() !== "zip") return;
    var hits = keys[normalise_(String(r[1]).replace(/\.zip$/i, ""))];
    if (!hits) return;
    hits.forEach(function (f) { out.push([r[1], r[4], r[0], f[1], f[0], r[11]]); });
    plan.push(["REVIEW", "", r[1], r[0], REVIEW_FOLDER + "/" + r[1],
               "Appears already extracted into the folder " + hits[0][0] +
               ". Check that folder is complete before approving.", r[10]]);
  });
  writeTab_(ss, "Zip vs Folder", out,
    "Each zip below has a folder of the same name beside it. Verify the folder " +
    "actually holds the archive's contents before approving these in the Plan.");
}


/** Same entity spelled differently across periods. Suggestion only. */
function buildNameVariants_(ss, folders) {
  var groups = {};
  folders.forEach(function (r) {
    if (Number(r[9]) !== 3) return;             // entity level
    var k = normalise_(r[1]);
    if (k) (groups[k] = groups[k] || []).push(r);
  });

  var out = [["Normalised key", "Spelling used", "Found under", "Path", "Link"]];
  Object.keys(groups).forEach(function (k) {
    var g = groups[k], spellings = {};
    g.forEach(function (r) { spellings[r[1]] = true; });
    if (Object.keys(spellings).length < 2) return;
    g.forEach(function (r) { out.push([k, r[1], String(r[0]).split("/")[1] || "", r[0], r[11]]); });
  });
  writeTab_(ss, "Name Variants", out,
    "The same folder name spelled differently in different periods. This is a " +
    "SUGGESTION - string matching cannot catch abbreviations (CTPL vs Cocetra " +
    "Tradelink) and will occasionally pair unrelated names. Check every row. " +
    "Renames are not auto-planned; ask for them once you have picked the spellings.");
}


function buildJunk_(files, plan) {
  files.forEach(function (r) {
    var n = String(r[1]).toLowerCase();
    if (JUNK.indexOf(n) > -1 || n.indexOf("~$") === 0) {
      plan.push(["REVIEW", "", r[1], r[0], REVIEW_FOLDER + "/" + r[1],
                 "Windows junk file, carries no content.", r[10]]);
    }
  });
}


/** Files loose at a level where everything else is a folder. */
function buildLoose_(ss, files, folders) {
  var folderDepths = {};
  folders.forEach(function (r) {
    var parent = String(r[0]).split("/").slice(0, -1).join("/");
    folderDepths[parent] = (folderDepths[parent] || 0) + 1;
  });

  var out = [["Name", "Size", "Sitting in", "Path", "Modified", "Link"]];
  files.forEach(function (r) {
    var parent = String(r[0]).split("/").slice(0, -1).join("/");
    if ((folderDepths[parent] || 0) >= 3) {     // parent is mostly folders
      out.push([r[1], r[4], parent, r[0], r[6], r[11]]);
    }
  });
  writeTab_(ss, "Loose Files", out,
    "Files sitting directly in a folder whose other contents are all subfolders - " +
    "usually unfiled documents. Destinations need judgement, so these are not " +
    "auto-planned. Tell Claude where they belong and it will add the rows.");
}


/** Are the file dates trustworthy, or is this a bulk upload? */
function buildDateWarning_(ss, files) {
  var byDay = {};
  files.forEach(function (r) {
    var d = String(r[5]).slice(0, 10);
    if (d) byDay[d] = (byDay[d] || 0) + 1;
  });
  var days = Object.keys(byDay).map(function (d) { return [d, byDay[d]]; })
                   .sort(function (a, b) { return b[1] - a[1]; });

  var out = [["Created date", "Files created that day", "Share of all files"]];
  var total = files.length || 1;
  days.slice(0, 10).forEach(function (d) {
    out.push([d[0], d[1], Math.round(d[1] / total * 100) + "%"]);
  });

  var top = days.length ? days[0][1] / total : 0;
  var note = top > 0.4
    ? "WARNING - " + Math.round(top * 100) + "% of files were created on " + days[0][0] +
      ". That is a bulk upload or a migration, which means the file dates are the " +
      "date they were uploaded, NOT the date of the documents. Do not sort by date: " +
      "take the year from the folder the file already sits in, or from its filename."
    : "File creation dates look naturally spread, so sorting by date is reasonable here.";
  writeTab_(ss, "Date Check", out, note);
}


function writePlan_(ss, plan) {
  var sh = resetSheet_(ss, "Plan");
  var note = "Type YES in the Approve column on rows you want, then run applyPlan. " +
             "Rows left blank are ignored. Nothing here has happened yet, and " +
             "applyPlan writes an Undo Log so any of it can be reversed.";
  sh.getRange(1, 1).setValue(note).setFontStyle("italic").setWrap(true);
  sh.getRange(2, 1, 1, PLAN_COLS.length).setValues([PLAN_COLS]).setFontWeight("bold");
  if (plan.length) sh.getRange(3, 1, plan.length, PLAN_COLS.length).setValues(plan);
  sh.setFrozenRows(2);
  sh.getRange(3, 2, Math.max(plan.length, 1), 1)
    .setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(["YES", "NO"], true).setAllowInvalid(true).build());
  sh.autoResizeColumns(1, PLAN_COLS.length);
  Logger.log("Plan: " + plan.length + " proposed rows (none approved yet)");
}


function buildSummary_(ss, files, folders, plan) {
  var bytes = 0, noMd5 = 0;
  files.forEach(function (r) {
    bytes += Number(r[4]) || 0;
    if (!r[8]) noMd5++;
  });
  writeTab_(ss, "Summary", [
    ["Metric", "Value"],
    ["Generated",                    new Date()],
    ["Root folder ID",               ROOT_FOLDER_ID],
    ["Folders",                      folders.length],
    ["Files",                        files.length],
    ["Total size (MB)",              Math.round(bytes / 1048576)],
    ["Google-native (no checksum)",  noMd5],
    ["Rows proposed in Plan",        plan.length],
    ["Rows approved so far",         0],
    ["", ""],
    ["NOTE", "This scan changed nothing. Files move only when you approve rows " +
             "in the Plan tab and run applyPlan."]
  ], "");
}


// ============================================================
//  PHASE 5: APPLY  (only rows marked YES)
// ============================================================

function applyPlan() {
  var ss = openOrCreateReport_();
  var plan = ss.getSheetByName("Plan");
  if (!plan) throw new Error("No Plan tab. Run runInventory first.");

  var last = plan.getLastRow();
  if (last < 3) { Logger.log("Plan is empty."); return; }

  var rows = plan.getRange(3, 1, last - 2, PLAN_COLS.length).getValues();
  var root = DriveApp.getFolderById(ROOT_FOLDER_ID);
  var undo = ss.getSheetByName("Undo Log") || ss.insertSheet("Undo Log");
  if (undo.getLastRow() === 0) {
    undo.getRange(1, 1, 1, UNDO_COLS.length).setValues([UNDO_COLS]).setFontWeight("bold");
    undo.setFrozenRows(1);
  }

  var done = 0, skipped = 0, collided = 0, failed = [];
  var acted = {};    // a plan can legitimately list one file twice - a zip can be
                     // both a byte-identical duplicate and the twin of its own
                     // extracted folder. First approved row wins. Acting twice
                     // would move an already-moved file and append an undo row
                     // whose "from parent" is the Review folder, which silently
                     // breaks undoLastRun.

  rows.forEach(function (r) {
    var action = String(r[0]).toUpperCase().trim();
    var ok     = String(r[1]).toUpperCase().trim() === "YES";
    var fileId = r[6];
    if (!ok || !fileId || action === "LEAVE") { skipped++; return; }
    if (acted[fileId]) { collided++; return; }
    acted[fileId] = true;

    try {
      var file = DriveApp.getFileById(fileId);
      var fromParent = file.getParents().hasNext() ? file.getParents().next().getId() : "";
      var oldName = file.getName();

      if (action === "REVIEW") {
        var review = childFolder_(root, REVIEW_FOLDER);
        file.moveTo(review);
        undo.appendRow([new Date(), "MOVE", fileId, fromParent, review.getId(), oldName, oldName]);

      } else if (action === "MOVE") {
        var dest = ensurePath_(root, String(r[4]));
        file.moveTo(dest);
        undo.appendRow([new Date(), "MOVE", fileId, fromParent, dest.getId(), oldName, oldName]);

      } else if (action === "RENAME") {
        var newName = String(r[4]).split("/").pop();
        file.setName(newName);
        undo.appendRow([new Date(), "RENAME", fileId, fromParent, fromParent, oldName, newName]);

      } else {
        skipped++; return;
      }
      done++;
    } catch (e) {
      // Files owned by other people cannot be moved - this is normal, report it.
      failed.push(r[2] + " -> " + e);
    }
  });

  Logger.log("=== APPLY DONE ===");
  Logger.log("Applied: " + done + "   Skipped (not approved): " + skipped +
             "   Already handled by an earlier row: " + collided +
             "   Failed: " + failed.length);
  failed.forEach(function (f) { Logger.log("  FAILED: " + f); });
  if (failed.length) {
    Logger.log("Failures are usually files owned by someone else - Drive does not " +
               "let you move those. Ask the owner, or ask them to run this.");
  }
  Logger.log("Everything applied is reversible: run undoLastRun.");
}


// ============================================================
//  UNDO
// ============================================================

function undoLastRun() {
  var ss = openOrCreateReport_();
  var undo = ss.getSheetByName("Undo Log");
  if (!undo || undo.getLastRow() < 2) { Logger.log("Nothing to undo."); return; }

  var rows = undo.getRange(2, 1, undo.getLastRow() - 1, UNDO_COLS.length).getValues();
  var back = 0, failed = 0;

  for (var i = rows.length - 1; i >= 0; i--) {     // newest first
    var r = rows[i];
    try {
      var file = DriveApp.getFileById(r[2]);
      if (r[1] === "MOVE") {
        file.moveTo(DriveApp.getFolderById(r[3]));
      } else if (r[1] === "RENAME") {
        file.setName(r[5]);
      }
      back++;
    } catch (e) {
      failed++;
      Logger.log("Could not undo " + r[5] + ": " + e);
    }
  }

  undo.clear();
  undo.getRange(1, 1, 1, UNDO_COLS.length).setValues([UNDO_COLS]).setFontWeight("bold");
  Logger.log("Reversed " + back + " actions. Failed: " + failed);
}


function cancelRun() {
  clearResumeTriggers_();
  PROPS.deleteProperty("PHASE");
  PROPS.deleteProperty("CURSOR");
  Logger.log("Cancelled. Nothing in the source folder was changed.");
}


// ============================================================
//  HELPERS
// ============================================================

/**
 * Strips case, punctuation and Indian corporate suffixes so
 * "Cocetra Tradelink Pvt. Ltd" and "cocetra tradelink" collapse together.
 * Deliberately conservative - it will not match abbreviations like CTPL,
 * and that is correct: guessing those produces false pairs.
 */
function normalise_(name) {
  return String(name)
    .toLowerCase()
    .replace(/[._\-()\[\],'"]/g, " ")
    .replace(/\b(pvt|private|ltd|limited|llp|co|company|the)\b/g, " ")
    .replace(/\b(19|20)\d{2}\s*[-\/]?\s*\d{2,4}\b/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/** Finds or creates a direct child folder by name. */
function childFolder_(parent, name) {
  var it = parent.getFoldersByName(name);
  return it.hasNext() ? it.next() : parent.createFolder(name);
}

/** Resolves "A/B/file.pdf" under root, creating folders as needed. */
function ensurePath_(root, path) {
  var parts = String(path).split("/").filter(function (p) { return p; });
  parts.pop();                                   // last element is the filename
  var cur = root;
  parts.forEach(function (p) { cur = childFolder_(cur, p); });
  return cur;
}

function flush_(sheet, buffer, width) {
  if (!buffer.length) return;
  sheet.getRange(sheet.getLastRow() + 1, 1, buffer.length, width).setValues(buffer);
}

function writeTab_(ss, name, rows, note) {
  var sh = resetSheet_(ss, name);
  if (note) {
    sh.getRange(1, 1).setValue(note).setFontStyle("italic").setWrap(true);
    sh.getRange(2, 1, 1, rows[0].length).setValues([rows[0]]).setFontWeight("bold");
    if (rows.length > 1) sh.getRange(3, 1, rows.length - 1, rows[0].length).setValues(rows.slice(1));
    sh.setFrozenRows(2);
  } else {
    sh.getRange(1, 1, rows.length, rows[0].length).setValues(rows);
    sh.getRange(1, 1, 1, rows[0].length).setFontWeight("bold");
    sh.setFrozenRows(1);
  }
  sh.autoResizeColumns(1, Math.min(rows[0].length, 8));
  Logger.log(name + ": " + Math.max(0, rows.length - 1) + " rows");
}

function resetSheet_(ss, name) {
  var sh = ss.getSheetByName(name);
  if (sh) { sh.clear(); sh.clearDataValidations(); return sh; }
  return ss.insertSheet(name);
}

function scheduleResume_() {
  clearResumeTriggers_();
  ScriptApp.newTrigger("runInventory").timeBased().after(60 * 1000).create();
}

function clearResumeTriggers_() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === "runInventory") ScriptApp.deleteTrigger(t);
  });
}

function stamp_() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "dd-MM-yyyy");
}
