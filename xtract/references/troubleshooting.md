# Xtract troubleshooting

Common errors users hit, with diagnosis and fix.

---

## "OCR is not supported for files of type application/vnd.google-apps.document"

**Symptom**: `Drive.Files.insert` returns HTTP 400 with reason
`ocrUnsupportedForContentType`, no matter what file type the user uploads.

**Root cause**: Google has deprecated Drive API's legacy free OCR feature.
No Apps Script workaround exists.

**Fix**: This skill uses OCR.space. If the user is seeing this error,
they're on an older script — replace with `assets/apps_script_template.js`.

---

## "TypeError: Cannot read properties of undefined (reading 'namedValues')"

**Cause**: User ran `onFormSubmitTrigger` directly. It needs the form-submit
event object.

**Fix**: Switch the function dropdown at the top of the editor to
`backfillExistingRows`, then Run.

---

## "Could not embed image in temp Doc: Invalid image data"

**Cause**: WebP / HEIC rejected by `DocumentApp.appendImage`.

**Fix**:
1. Replace script with `assets/apps_script_template.js` (avoids appendImage).
2. Lock Google Form's Attachment to PDF + Image (not "any file type").

---

## "OCR.space error: unable to recognize image type"

**Causes & fixes**:
- File > 1 MB (free plan) → compress or use PDF.
- HEIC from iPhone → Settings → Camera → Formats → "Most Compatible".
- Corrupt file → re-download and re-upload.

---

## "NO ITEMS PARSED" with valid OCR text

Check the execution log between `=== Full OCR text ===` and `=== END ===`.

Common causes:
- Unit not in `validUnits` list → add it.
- OCR misread numbers as letters (l vs 1, O vs 0) → improve image quality.
- Table layout differs from expected → adjust index offsets in `parseLineItems`.

---

## Voucher No. shows "Due" or other junk

**Cause**: Old voucher regex captured the next non-whitespace token (often
"Due" from "Due Date:") when voucher field was empty.

**Fix**: Current template requires at least one digit in the captured
value. Widen alternation if the invoice uses a different label (Reference,
GST Inv).

---

## Duplicate rows after each submission

**Cause**: Two `On form submit` triggers installed.

**Fix**: Apps Script → Triggers → delete all but one trigger.

True duplicates share File Link AND Timestamp AND `#`/Description.
Legitimate multi-item rows share File Link and Timestamp but differ on
`#` and Description.

---

## Blank "Submitted By" despite form being filled

**Cause**: Multi-line form question titles produce headers with literal
newlines.

**Fix**: Current template's `getField` helper normalizes whitespace.

---

## When to escalate to Document AI

Recommend Google Cloud Document AI if:
- Volume > 1,000/month (OCR.space free tier limit).
- Need structured field extraction without custom regex.
- Multi-page PDFs with varying layouts.
- Multiple languages mixed on one invoice.

Document AI's Invoice Parser returns labeled JSON. Setup involves GCP
project, service account, processor creation. Cost ~$0.05/page beyond
the 100/month free tier.
