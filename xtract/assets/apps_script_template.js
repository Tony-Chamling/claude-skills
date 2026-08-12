/**
 * Xtract — Google Form invoice extractor
 *
 * Reads form responses (file upload of an invoice/voucher), OCRs the
 * attachment via OCR.space, parses voucher number + line items, and
 * writes one row per line item into the "Extracted Data" tab.
 *
 * Required sheet structure:
 *   "Form Responses 1" — auto-created by Google Forms when linking the form
 *   "Extracted Data"   — create manually with these headers in row 1:
 *     Timestamp | Voucher No. | Submitted By | File Link |
 *     # | Description | Quantity | Unit | Price/Unit | Amount
 *
 * Setup:
 *   1. Get an OCR.space free API key from https://ocr.space/ocrapi/freekey
 *   2. Paste it into OCRSPACE_API_KEY below
 *   3. Trigger: Apps Script → Triggers → Add Trigger
 *      Function: onFormSubmitTrigger, Source: From spreadsheet, Event: On form submit
 */

const OCRSPACE_API_KEY = 'PASTE_YOUR_OCRSPACE_KEY_HERE';

function onFormSubmitTrigger(e) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const outSheet = ss.getSheetByName('Extracted Data');
  if (!outSheet) throw new Error('Tab "Extracted Data" not found.');

  // Flexible header lookup — handles "\nSubmitted By", trailing whitespace, etc.
  const v = e.namedValues;
  const getField = (label) => {
    const norm = s => (s || '').replace(/\s+/g, '').toLowerCase();
    const key = Object.keys(v).find(k => norm(k) === norm(label));
    return key && v[key] && v[key][0] ? v[key][0] : '';
  };

  const timestamp = getField('Timestamp') || new Date();
  const submitter = getField('Submitted By');
  const fileUrl   = getField('Attachment');

  if (!fileUrl) {
    outSheet.appendRow([timestamp, '', submitter, '', '', 'NO ATTACHMENT', '', '', '', '']);
    return;
  }
  const idMatch = fileUrl.match(/[-\w]{25,}/);
  if (!idMatch) {
    outSheet.appendRow([timestamp, '', submitter, fileUrl, '', 'BAD URL', '', '', '', '']);
    return;
  }

  let ocrText = '', mimeFound = '';
  try {
    const file = DriveApp.getFileById(idMatch[0]);
    mimeFound = file.getMimeType();
    ocrText = runOcr(file);
  } catch (err) {
    Logger.log('Extraction failed: ' + err.message);
    outSheet.appendRow([timestamp, '', submitter, fileUrl, '',
      'OCR ERROR (mime=' + mimeFound + '): ' + err.message, '', '', '', '']);
    return;
  }

  Logger.log('=== Full OCR text ===\n' + ocrText + '\n=== END ===');

  const voucherMatch = ocrText.match(
    /(?:Voucher|Invoice|Vch|Bill)\s*(?:No\.?|#)\s*[:\-]?\s*([A-Za-z0-9\/\-]*\d[A-Za-z0-9\/\-]*)/
  );
  const voucherNo = voucherMatch ? voucherMatch[1] : '';
  const items = parseLineItems(ocrText);

  if (items.length === 0) {
    outSheet.appendRow([timestamp, voucherNo, submitter, fileUrl, '',
      'NO ITEMS PARSED', '', '', '', '']);
    return;
  }
  items.forEach(item => {
    outSheet.appendRow([timestamp, voucherNo, submitter, fileUrl,
      item.sno, item.desc, item.qty, item.unit, item.price, item.amount]);
  });
}

function runOcr(file) {
  const mime = (file.getMimeType() || '').toLowerCase();
  const name = file.getName();
  Logger.log('--- runOcr (OCR.space) --- ' + name + ' | ' + mime);

  if (mime === 'application/vnd.google-apps.document') {
    return DocumentApp.openById(file.getId()).getBody().getText();
  }

  const response = UrlFetchApp.fetch('https://api.ocr.space/parse/image', {
    method: 'post',
    payload: {
      apikey: OCRSPACE_API_KEY,
      language: 'eng',
      isTable: 'true',
      OCREngine: '2',
      file: file.getBlob()
    },
    muteHttpExceptions: true
  });

  const result = JSON.parse(response.getContentText());
  if (result.IsErroredOnProcessing) {
    throw new Error('OCR.space error: ' + JSON.stringify(result.ErrorMessage));
  }
  const text = (result.ParsedResults && result.ParsedResults[0])
               ? result.ParsedResults[0].ParsedText : '';
  Logger.log('OCR.space text length: ' + text.length);
  return text;
}

function parseLineItems(text) {
  const items = [];
  const validUnits = {};
  ['Kg','Box','Carton','Liter','Litre','Bag','Pcs','Nos','Unit',
   'Pkt','Set','Pkg','Roll','Mtr','Meter','Ltr','Gm','Gms'].forEach(u => {
    validUnits[u.toLowerCase()] = u;
  });

  text.split('\n').forEach(line => {
    const cells = line.split(/\t|\s{2,}/).map(c => c.trim()).filter(c => c !== '');
    if (cells.length < 5) return;

    let unitIdx = -1;
    for (let i = 1; i < cells.length; i++) {
      if (validUnits[cells[i].toLowerCase()]) { unitIdx = i; break; }
    }
    if (unitIdx === -1) return;

    const qty    = parseFloat(cells[unitIdx - 1]);
    const price  = parseFloat(cells[unitIdx + 1]);
    const amount = parseFloat(cells[unitIdx + 2]);
    if (isNaN(qty) || isNaN(price) || isNaN(amount)) return;

    let sno = '';
    let descStart = 0;
    if (/^\d{1,2}$/.test(cells[0])) {
      sno = cells[0];
      descStart = 1;
    }
    const desc = cells.slice(descStart, unitIdx - 1).join(' ').trim();
    if (!desc) return;

    items.push({
      sno: sno,
      desc: desc,
      qty: qty,
      unit: validUnits[cells[unitIdx].toLowerCase()],
      price: price,
      amount: amount
    });
  });

  items.forEach((item, i) => { if (!item.sno) item.sno = String(i + 1); });
  return items;
}

/**
 * Run this MANUALLY once to backfill existing form-response rows.
 * In Apps Script editor → function dropdown → backfillExistingRows → Run.
 * (Do NOT run onFormSubmitTrigger directly — it needs the event object
 *  Google Forms passes on submit.)
 */
function backfillExistingRows() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const formSheet = ss.getSheets().find(s =>
    s.getName().toLowerCase().indexOf('form responses') === 0
  );
  if (!formSheet) throw new Error('Form Responses sheet not found.');

  const data = formSheet.getDataRange().getValues();
  const headers = data[0];
  Logger.log('Headers: ' + JSON.stringify(headers));
  Logger.log('Rows to process: ' + (data.length - 1));

  for (let i = 1; i < data.length; i++) {
    const row = data[i];
    if (!row[0]) continue;
    Logger.log('=== Row ' + i + ' ===');
    const e = { namedValues: {} };
    headers.forEach((h, idx) => { e.namedValues[h] = [row[idx]]; });
    try {
      onFormSubmitTrigger(e);
    } catch (err) {
      Logger.log('Row ' + i + ' failed: ' + err.message);
    }
  }
  Logger.log('Backfill complete.');
}
