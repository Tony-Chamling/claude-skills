/***************************************************************************
 * Xtract - App #2 (SERVERLESS):  Google Form -> OCR.space -> Google Sheet
 *
 * On every form submit this script downloads the uploaded bill, OCRs it with
 * OCR.space, parses INVOICE-LEVEL fields (date, invoice no, vendor, billed-to,
 * GSTIN, PAN, bank/A-c/IFSC, total), and appends ONE row to the "Invoices"
 * tab. No PC, no Google Drive for Desktop, no run.bat - it runs entirely in
 * Google's cloud, 24/7.
 *
 * SETUP (once):
 *   1. The Form must be LINKED to THIS spreadsheet (Form > Responses >
 *      green Sheets icon > select this spreadsheet). That creates a
 *      "Form Responses 1" tab here.
 *   2. Extensions > Apps Script > paste this whole file over Code.gs > Save.
 *   3. Paste your OCR.space key into OCRSPACE_API_KEY below (free key:
 *      https://ocr.space/ocrapi/freekey ).
 *   4. Triggers (clock icon) > Add Trigger:
 *        Function: onFormSubmitTrigger | Event source: From spreadsheet |
 *        Event type: On form submit.  Install EXACTLY ONE (two = duplicates).
 *   5. To import already-submitted rows: function dropdown ->
 *      backfillExistingRows -> Run (authorize when asked).
 *
 * LIMIT: OCR.space free tier reads the first page(s) of a PDF only. Photos
 * and single-page bills read fully. Multi-page PDF e-invoices may miss later
 * pages (bank details) - those are better run through the desktop app (#1).
 ***************************************************************************/

var OCRSPACE_API_KEY = 'PASTE-YOUR-OCRSPACE-KEY-HERE';
var SHEET_NAME = 'Invoices';

var HEADERS = [
  "Date", "Invoice No.", "Vendor Name", "Billed To", "Vendor GSTIN",
  "Vendor PAN", "Bank Name", "A/c No.", "IFSC", "Total Invoice Amount",
  "Source File", "Review", "Submitted By", "Captured At"
];

// GSTIN -> correct vendor name. A bill's GSTIN reads reliably even when OCR
// garbles the printed name, so this pins the right vendor. Add lines freely.
var KNOWN_VENDORS = {
  "19AEQPH8249N1ZJ": "V B N Enterprise"
};

// Vendor names that are hard to read (printed as a LOGO, e.g. "Manna Dey").
// If the name appears anywhere in the OCR text it is used verbatim. Add freely.
var KNOWN_VENDOR_NAMES = ["Manna Dey"];

// Your OWN group entities (the "Billed To" on purchase bills). Add more here.
var KNOWN_BUYERS = ["VKA Developers"];

var KNOWN_BANKS = [
  "STATE BANK OF INDIA", "PUNJAB NATIONAL BANK", "BANK OF BARODA",
  "UNION BANK OF INDIA", "CENTRAL BANK OF INDIA", "INDIAN BANK",
  "INDIAN OVERSEAS BANK", "BANK OF INDIA", "CANARA BANK", "UCO BANK",
  "HDFC BANK", "ICICI BANK", "AXIS BANK", "KOTAK MAHINDRA BANK",
  "YES BANK", "INDUSIND BANK", "IDBI BANK", "IDFC FIRST BANK",
  "BANDHAN BANK", "FEDERAL BANK"
];

// ---------------------------------------------------------------------------
// Form-submit entry point
// ---------------------------------------------------------------------------
function onFormSubmitTrigger(e) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = getOrCreateInvoices_(ss);

  var v = (e && e.namedValues) ? e.namedValues : {};
  var getField = function (label) {
    var norm = function (s) { return (s || '').replace(/\s+/g, '').toLowerCase(); };
    var keys = Object.keys(v);
    for (var i = 0; i < keys.length; i++) {
      if (norm(keys[i]) === norm(label)) {
        return (v[keys[i]] && v[keys[i]][0]) ? String(v[keys[i]][0]) : '';
      }
    }
    return '';
  };

  var submitter = getField('Submitted By');
  var fileUrl = getField('Attachment') || firstDriveUrl_(v);

  var rec = blankRec_();
  rec["Submitted By"] = submitter;

  if (!fileUrl) {
    rec["Review"] = "⚠ CHECK: no attachment";
    writeRow_(sh, rec);
    return;
  }
  var idMatch = fileUrl.match(/[-\w]{25,}/);
  if (!idMatch) {
    rec["Review"] = "⚠ CHECK: bad file link";
    writeRow_(sh, rec);
    return;
  }

  var ocrText = '', name = '';
  try {
    var file = DriveApp.getFileById(idMatch[0]);
    name = file.getName();
    ocrText = runOcr_(file);
  } catch (err) {
    rec["Source File"] = name || fileUrl;
    rec["Review"] = "⚠ CHECK: OCR error - " + err.message;
    writeRow_(sh, rec);
    return;
  }

  Logger.log('=== OCR text (' + name + ') ===\n' + ocrText + '\n=== END ===');

  rec = parseInvoice_(ocrText, name);
  if (!submitter) submitter = submittedByFromName_(name);
  rec["Submitted By"] = submitter;
  writeRow_(sh, rec);
}

// ---------------------------------------------------------------------------
// OCR.space
// ---------------------------------------------------------------------------
function runOcr_(file) {
  var mime = (file.getMimeType() || '').toLowerCase();
  if (mime === 'application/vnd.google-apps.document') {
    return DocumentApp.openById(file.getId()).getBody().getText();
  }
  var resp = UrlFetchApp.fetch('https://api.ocr.space/parse/image', {
    method: 'post',
    payload: {
      apikey: OCRSPACE_API_KEY,
      language: 'eng',
      isTable: 'true',
      scale: 'true',
      OCREngine: '2',
      file: file.getBlob()
    },
    muteHttpExceptions: true
  });
  var result = JSON.parse(resp.getContentText());
  if (result.IsErroredOnProcessing) {
    throw new Error('OCR.space: ' + JSON.stringify(result.ErrorMessage));
  }
  var pages = result.ParsedResults || [];
  var parts = [];
  for (var i = 0; i < pages.length; i++) parts.push(pages[i].ParsedText || '');
  return parts.join('\n');
}

// ---------------------------------------------------------------------------
// Invoice-level parsing (ported from the desktop engine)
// ---------------------------------------------------------------------------
function parseInvoice_(text, sourceName) {
  var rec = blankRec_();
  rec["Source File"] = sourceName || '';

  var idd = parseInvNoDate_(text);
  rec["Invoice No."] = idd.inv;
  rec["Date"] = idd.date;
  rec["Vendor GSTIN"] = parseGstin_(text);
  rec["Vendor PAN"] = parsePan_(text, rec["Vendor GSTIN"]);
  rec["Bank Name"] = parseBankName_(text);
  rec["A/c No."] = parseAccountNo_(text);
  rec["IFSC"] = parseIfsc_(text);
  rec["Total Invoice Amount"] = parseTotal_(text);
  rec["Vendor Name"] = parseVendorName_(text);
  rec["Billed To"] = parseBilledTo_(text);

  var g = (rec["Vendor GSTIN"] || '').toUpperCase().replace(/\s+/g, '');
  if (g && KNOWN_VENDORS[g]) {
    rec["Vendor Name"] = KNOWN_VENDORS[g];          // GSTIN pin (most reliable)
  } else {
    var vn = matchKnownVendorName_(text);           // curated logo-name list
    if (vn) rec["Vendor Name"] = vn;
  }

  rec["Review"] = reviewNote_(rec);
  return rec;
}

function parseGstin_(t) {
  var m = t.match(/\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z]/);
  return m ? m[0] : '';
}

function parsePan_(t, gstin) {
  var m = t.match(/Company[’'`´]?s?\s*PAN\s*:?\s*([A-Z]{5}\d{4}[A-Z])/i);
  if (m) return m[1].toUpperCase();
  m = t.match(/PAN[\s:]+([A-Z]{5}\d{4}[A-Z])/i);
  if (m) return m[1].toUpperCase();
  if (gstin && gstin.length >= 12) {
    var cand = gstin.substring(2, 12);
    if (/^[A-Z]{5}\d{4}[A-Z]$/.test(cand)) return cand;
  }
  return '';
}

function parseIfsc_(t) {
  var m = t.match(/\b([A-Z]{4}0[A-Z0-9]{6})\b/);
  return m ? m[1] : '';
}

function parseAccountNo_(t) {
  var m = t.match(/(?:A\/c|Account|Bank\s*Account)\s*(?:No\.?|Number)?\s*[:\-]?\s*(\d{6,})/i);
  return m ? m[1] : '';
}

function parseBankName_(t) {
  var m = t.match(/Bank\s*Name\s*:?\s*([^\n]+)/i);
  if (m) {
    // OCR.space table mode can merge other columns onto this line (tab- or
    // multi-space-separated). Keep only the first cell, then strip trailers.
    var b = m[1].split('\t')[0].split(/\s{2,}/)[0].trim();
    b = b.replace(/\s*A\/?C[-:\s]*\d+.*$/i, '')
         .replace(/\s+&\s+IFS.*$/i, '')
         .replace(/\s+Branch.*$/i, '')
         .replace(/\s+Total\b.*$/i, '')
         .replace(/\s+Account\b.*$/i, '').trim();
    if (b && !/\d{4,}/.test(b)) {
      var nb = b.toUpperCase().replace(/\s+/g, '');
      for (var k = 0; k < KNOWN_BANKS.length; k++) {
        if (nb.indexOf(KNOWN_BANKS[k].replace(/\s+/g, '')) >= 0) return KNOWN_BANKS[k];
      }
      return b;
    }
  }
  var ns = t.toUpperCase().replace(/\s+/g, '');
  for (var i = 0; i < KNOWN_BANKS.length; i++) {
    if (ns.indexOf(KNOWN_BANKS[i].replace(/\s+/g, '')) >= 0) return KNOWN_BANKS[i];
  }
  return '';
}

function parseTotal_(t) {
  function fnum(s) { var n = parseFloat(String(s).replace(/,/g, '')); return isNaN(n) ? 0 : n; }
  var AMT = /\d[\d,]*(?:\.\d{1,2})?/g;
  var labeled = [];
  t.split('\n').forEach(function (ln) {
    if (/(grand\s*total|total\s*bill\s*amount|total\s*amount|amount\s*(?:payable|after\s*tax|chargeable)|net\s*payable|total\b)/i.test(ln)) {
      var mm = ln.match(AMT);
      if (mm) mm.forEach(function (x) { labeled.push(fnum(x)); });
    }
  });
  labeled = labeled.filter(function (x) { return x >= 1; });
  if (labeled.length) return fmtAmt_(Math.max.apply(null, labeled));
  var dm = t.match(/\d[\d,]*\.\d{2}/g), decs = [];
  if (dm) dm.forEach(function (x) { var n = fnum(x); if (n > 0) decs.push(n); });
  if (decs.length) return fmtAmt_(Math.max.apply(null, decs));
  return '';
}

function fmtAmt_(n) {
  return n.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function parseInvNoDate_(t) {
  var inv = '', date = '';
  var DATE_RE = /\d{1,2}-[A-Za-z]{3}-\d{2,4}/g;
  var DATE_SLASH = '\\d{1,2}[\\/.\\-]{1,2}\\d{1,2}[\\/.\\-]{1,2}\\d{2,4}';

  var marker = t.match(/Invoice\s+No\.?\s+Dated/);
  var dates = [], dm;
  while ((dm = DATE_RE.exec(t)) !== null) dates.push({ s: dm[0], i: dm.index });

  if (marker) {
    var mEnd = marker.index + marker[0].length;
    for (var k = 0; k < dates.length; k++) {
      if (dates[k].i > mEnd) {
        date = dates[k].s;
        var toks = t.substring(mEnd, dates[k].i).split(/\s+/);
        for (var j = toks.length - 1; j >= 0; j--) {
          var tk = toks[j];
          if (/\d/.test(tk) && !/^(Dated|No\.?)$/.test(tk) && tk.length >= 3) {
            inv = tk.replace(/[,;]+$/, ''); break;
          }
        }
        break;
      }
    }
  }
  if (!date && dates.length >= 2) date = dates[1].s;
  else if (!date && dates.length) date = dates[0].s;
  if (!date) {
    var m = t.match(new RegExp('Date[^0-9A-Za-z]{0,8}(' + DATE_SLASH + ')', 'i'));
    if (!m) m = t.match(new RegExp('(' + DATE_SLASH + ')'));
    if (m) date = m[1].replace(/([\/.\-]){2,}/g, '$1');
  }
  if (!inv) {
    var im = t.match(/(?:Invoice|Bill|Inv|Vch|Voucher)\s*No\.?\s*[:\-]?\s*([A-Za-z0-9\/\-]*\d[A-Za-z0-9\/\-]*)/i);
    if (im) inv = im[1].replace(/[,;]+$/, '');
  }
  return { inv: inv, date: date };
}

function skipVendorLine_(s) {
  return /^(Tax\s*Invoice|e-?Invoice|IRN|Ack|GSTIN|State\s+Name|E-?Mail|Email|Phone|Ph\b|Mob|MOB|Contact|Address|ISE|AD\s+CODE|To\b|Date\b|Respected|Original\b|Original\s*For|Duplicate|Triplicate|Recip|Receip|ALL\s*KINDS?|GENERAL\s+ORDER|Civil\s+Contractor|Steel\s+Structure)/i.test(s);
}

function matchKnownVendorName_(text) {
  var flat = norm_(text);
  for (var i = 0; i < KNOWN_VENDOR_NAMES.length; i++) {
    var key = norm_(KNOWN_VENDOR_NAMES[i]);
    if (key.length >= 4 && flat.indexOf(key) >= 0) return KNOWN_VENDOR_NAMES[i];
  }
  return '';
}

function parseVendorName_(t) {
  var m = t.match(/([A-Z][A-Z0-9&.\-, ]{5,}?)\s+Invoice\s+No\.?\s+Dated/);
  if (m) return m[1].trim();
  var lines = t.split('\n'), i, s;
  // (a) first ALL-CAPS letterhead line (skip labels / taglines / the buyer)
  for (i = 0; i < Math.min(20, lines.length); i++) {
    s = lines[i].trim();
    if (s.length < 8) continue;
    if (skipVendorLine_(s) || matchKnownBuyer_(s)) continue;
    if (/^[A-Z][A-Z0-9&.\-, ]{6,}$/.test(s)) return s;
  }
  // (b) mixed-case letterhead name near the top (e.g. a logo like "Manna Dey"):
  //     first "name-like" cell, taken before a tab / 2+ spaces, that isn't a
  //     phone, label, tagline, or the buyer.
  for (i = 0; i < Math.min(6, lines.length); i++) {
    var cell = lines[i].split('\t')[0].split(/\s{2,}/)[0].trim();
    if (cell.length < 3 || cell.length > 40) continue;
    if (/\d/.test(cell)) continue;
    if (skipVendorLine_(cell) || matchKnownBuyer_(cell)) continue;
    var letters = (cell.match(/[A-Za-z]/g) || []).length;
    var nonspace = cell.replace(/\s/g, '').length;
    if (nonspace && letters >= nonspace * 0.7) return cell;
  }
  return '';
}

function parseBilledTo_(t) {
  var cand = billedToLayout_(t);
  if (cand) return matchKnownBuyer_(cand) || cand;
  return matchKnownBuyer_(t);
}

function billedToLayout_(t) {
  var lines = t.split('\n'), i, j;
  for (i = 0; i < lines.length; i++) {
    if (/Buyer\s*\(\s*Bill\s*to\s*\)/i.test(lines[i])) {
      for (j = i + 1; j < Math.min(i + 3, lines.length); j++) {
        if (lines[j].trim()) return lines[j].trim();
      }
      break;
    }
  }
  for (i = 0; i < lines.length; i++) {
    var mn = lines[i].match(/Buyer'?s?\s*Name\s*:?\s*(\S.*)$/i);
    if (mn && mn[1].trim()) return mn[1].trim().replace(/,+$/, '');
  }
  for (i = 0; i < lines.length; i++) {
    var mt = lines[i].match(/^\s*To\b[,:\s]+(.+)$/i);
    if (mt) {
      var c = mt[1].split(/\s{2,}|\s+Date\b/)[0].trim().replace(/,+$/, '');
      if (c.length >= 3 && !/^(whom|the\s|be\b)/i.test(c)) return c;
    }
    if (/^\s*To\s*[,:]?\s*$/i.test(lines[i])) {
      for (j = i + 1; j < Math.min(i + 3, lines.length); j++) {
        if (lines[j].trim()) return lines[j].trim().replace(/,+$/, '');
      }
      break;
    }
  }
  return '';
}

function norm_(s) { return (s || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); }

function matchKnownBuyer_(text) {
  var lines = text.split('\n').map(norm_).filter(function (x) { return x; });
  var flat = lines.join('');
  for (var bi = 0; bi < KNOWN_BUYERS.length; bi++) {
    var canon = KNOWN_BUYERS[bi];
    var key = norm_(canon);
    if (key.length < 4) continue;
    // signature = first token + first 3 of the second token (e.g. "VKADEV"),
    // survives OCR garbling a handwritten buyer name.
    var toks = canon.toUpperCase().split(/\s+/).filter(function (x) { return x; });
    var sig = toks.length >= 2 ? (norm_(toks[0]) + norm_(toks[1]).substring(0, 3)) : '';
    if (sig.length >= 5 && flat.indexOf(sig) >= 0) return canon;
    var n = key.length;
    for (var li = 0; li < lines.length; li++) {
      var tok = lines[li];
      if (tok.length < 4) continue;
      if (tok.indexOf(key) >= 0 || key.indexOf(tok) >= 0) return canon;
      var windows = tok.length <= n ? [tok] : [];
      for (var w = 0; w + n <= tok.length; w++) windows.push(tok.substr(w, n));
      for (var wi = 0; wi < windows.length; wi++) {
        if (ratio_(windows[wi], key) >= 0.80) return canon;
      }
    }
  }
  return '';
}

function ratio_(a, b) {
  var d = lev_(a, b), m = Math.max(a.length, b.length);
  return m ? 1 - d / m : 0;
}

function lev_(a, b) {
  var al = a.length, bl = b.length;
  if (!al) return bl;
  if (!bl) return al;
  var prev = [], cur = [], i, j;
  for (j = 0; j <= bl; j++) prev[j] = j;
  for (i = 1; i <= al; i++) {
    cur[0] = i;
    for (j = 1; j <= bl; j++) {
      var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
    }
    for (j = 0; j <= bl; j++) prev[j] = cur[j];
  }
  return prev[bl];
}

function reviewNote_(rec) {
  var issues = [];
  function has(k) { return !!(rec[k] && String(rec[k]).trim()); }
  if (!has("Vendor Name")) issues.push("no vendor");
  if (!has("Total Invoice Amount")) issues.push("no total");
  var bank = [has("Bank Name"), has("A/c No."), has("IFSC")];
  if ((bank[0] || bank[1] || bank[2]) && !(bank[0] && bank[1] && bank[2])) {
    issues.push("bank info incomplete");
  }
  return issues.length ? ("⚠ CHECK: " + issues.join(", ")) : "";
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
function blankRec_() {
  var r = {};
  for (var i = 0; i < HEADERS.length; i++) r[HEADERS[i]] = '';
  return r;
}

function getOrCreateInvoices_(ss) {
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) sh = ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
  }
  return sh;
}

function writeRow_(sh, rec) {
  rec["Captured At"] = Utilities.formatDate(
    new Date(), SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone(), "yyyy-MM-dd HH:mm");
  var row = [];
  for (var i = 0; i < HEADERS.length; i++) {
    var val = rec[HEADERS[i]];
    row.push((val !== undefined && val !== null) ? val : '');
  }
  sh.appendRow(row);
}

function firstDriveUrl_(v) {
  var keys = Object.keys(v);
  for (var i = 0; i < keys.length; i++) {
    var arr = v[keys[i]];
    if (!arr) continue;
    for (var j = 0; j < arr.length; j++) {
      var val = String(arr[j] || '');
      if (/https?:\/\//.test(val) && /(drive\.google\.com|[-\w]{25,})/.test(val)) return val;
    }
  }
  return '';
}

function submittedByFromName_(fn) {
  fn = fn || '';
  var em = fn.match(/[\w.+\-]+@[\w-]+\.[\w.\-]+/);
  if (em) return em[0].replace(/\.(pdf|jpe?g|png|bmp|tiff?|webp)$/i, '');
  var stem = fn.replace(/\.(pdf|jpe?g|png|bmp|tiff?|webp)$/i, '');
  if (stem.indexOf(' - ') >= 0) {
    var parts = stem.split(' - ');
    return parts[parts.length - 1].trim();
  }
  return '';
}

/**
 * Run MANUALLY (function dropdown -> backfillExistingRows -> Run) to import
 * already-submitted form responses. Do NOT run onFormSubmitTrigger directly -
 * it needs the submit event object.
 */
function backfillExistingRows() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var formSheet = null, sheets = ss.getSheets();
  for (var s = 0; s < sheets.length; s++) {
    if (sheets[s].getName().toLowerCase().indexOf('form responses') === 0) { formSheet = sheets[s]; break; }
  }
  if (!formSheet) throw new Error('No "Form Responses" tab found - link the Form to this sheet first.');

  var data = formSheet.getDataRange().getValues();
  var headers = data[0];
  Logger.log('Headers: ' + JSON.stringify(headers));
  for (var i = 1; i < data.length; i++) {
    if (!data[i][0]) continue;
    var e = { namedValues: {} };
    for (var c = 0; c < headers.length; c++) e.namedValues[headers[c]] = [data[i][c]];
    try { onFormSubmitTrigger(e); }
    catch (err) { Logger.log('Row ' + i + ' failed: ' + err.message); }
  }
  Logger.log('Backfill complete.');
}
