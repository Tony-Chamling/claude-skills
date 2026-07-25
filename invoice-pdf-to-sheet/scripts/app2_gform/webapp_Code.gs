/***************************************************************************
 * Xtract - Google Sheet receiver (App #2)
 *
 * Paste this into your shared Google Sheet:
 *   Extensions > Apps Script > paste over Code.gs > Save.
 * Then change TOKEN below to a long random secret, and put the SAME value
 * in config.txt (TOKEN=...) on the engine PC.
 *
 * Deploy:  Deploy > New deployment > type "Web app"
 *          Execute as: Me
 *          Who has access: Anyone
 *          Copy the /exec URL into config.txt (WEBAPP_URL=...).
 *
 * The engine POSTs {token, rows:[{...}]}; this appends one row each to the
 * "Invoices" sheet (created automatically) and stamps the capture time.
 ***************************************************************************/

var TOKEN = "CHANGE-ME-to-a-long-random-secret";
var SHEET_NAME = "Invoices";

var HEADERS = [
  "Date", "Invoice No.", "Vendor Name", "Billed To", "Vendor GSTIN",
  "Vendor PAN", "Bank Name", "A/c No.", "IFSC", "Total Invoice Amount",
  "Source File", "Review", "Submitted By", "Captured At"
];

function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents);
    if (!body || body.token !== TOKEN) {
      return _json({ ok: false, error: "bad token" });
    }

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName(SHEET_NAME);
    if (!sh) {
      sh = ss.insertSheet(SHEET_NAME);
    }
    if (sh.getLastRow() === 0) {
      sh.appendRow(HEADERS);
      sh.setFrozenRows(1);
      sh.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
    }

    var rows = body.rows || [];
    var now = new Date();
    var stamp = Utilities.formatDate(now, ss.getSpreadsheetTimeZone(), "yyyy-MM-dd HH:mm");
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      out.push(HEADERS.map(function (h) {
        if (h === "Captured At") return stamp;
        return (r[h] !== undefined && r[h] !== null) ? r[h] : "";
      }));
    }
    if (out.length > 0) {
      sh.getRange(sh.getLastRow() + 1, 1, out.length, HEADERS.length).setValues(out);
    }
    return _json({ ok: true, added: out.length });
  } catch (err) {
    return _json({ ok: false, error: String(err) });
  }
}

function doGet() {
  // Lets you confirm the web app is live by opening the URL in a browser.
  return _json({ ok: true, service: "Xtract receiver", time: new Date() });
}

function _json(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
