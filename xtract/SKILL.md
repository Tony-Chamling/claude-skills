---
name: xtract
description: Build an automated pipeline that extracts data from invoice/voucher/receipt files uploaded via a Google Form and writes one row per line item into a Google Sheet. Use this skill whenever the user wants to auto-capture form attachment contents into a sheet, OCR invoices into structured rows, automate voucher data entry, set up a Google Form + Apps Script + OCR pipeline, or build an invoice ingestion workflow. Also triggers for phrases like "auto-capture form attachment", "extract invoice fields to sheet", "Google Form OCR automation", "voucher number from attachment", or whenever someone describes uploading invoices/bills/receipts to a form and wanting the line items to appear in a spreadsheet.
---

# Xtract — Google Form → Sheet invoice extractor

Builds an end-to-end pipeline where a submitter uploads an invoice/voucher
image or PDF via a Google Form, and Apps Script automatically OCRs it and
writes one row per line item into a Google Sheet — capturing the Voucher
No., Description, Quantity, Unit, Price, and Amount.

## Not this skill

Both this skill and `invoice-pdf-to-sheet` are called "Xtract". This one is the
**Google Form → Apps Script → Sheet** pipeline, and it needs a Google account.

| The job | Use instead |
|---|---|
| Bills already on disk, output an `.xlsx` | `invoice-pdf-to-sheet` |
| Must run offline, or no Google account involved | `invoice-pdf-to-sheet` |
| A Sheets tracker/checklist that isn't invoice ingestion | `google-sheets-ops-tracker` |

## When to invoke this skill

This skill applies whenever the user is trying to automatically populate a
Google Sheet from files attached to a Google Form. Common phrasings:

- "auto-capture invoice details from form attachment"
- "Google Form file upload → extract data → Google Sheet"
- "voucher number and line items from uploaded PDF/image"
- "automate data entry from invoices/bills/receipts"
- "OCR the attachment and write to sheet"

It does NOT apply for:
- One-off OCR of a single file (just use Vision API or an online tool)
- Form responses that already contain typed data (no OCR needed; standard
  Forms → Sheets linking is enough)
- Extracting from non-Google sources (Excel attachments in email, Slack
  uploads, etc.) — different workflow

## What gets built

Three things, in this order:

1. **Google Form** with a file-upload question (the attachment) plus a
   "Submitted By" name field.
2. **Google Sheet** auto-linked to the form, with an extra tab called
   `Extracted Data` where the parsed rows land.
3. **Apps Script** bound to the sheet that runs on form submit:
   downloads the attachment, OCRs it via OCR.space, parses voucher
   number and line items, and writes them.

## Why OCR.space (not Drive's OCR or Vision API)

Drive's free OCR (`Drive.Files.insert` with `ocr: true`) has been
deprecated in many Workspace tenants — it returns
`ocrUnsupportedForContentType` no matter what file type you upload. There
is no Apps Script workaround.

Cloud Vision API works but requires enabling billing on a GCP project
(even though the free tier is generous). Many users balk at adding a card.

OCR.space gives you ~25,000 OCR calls per month free, requires only an
email signup, accepts WebP/HEIC/PDF/JPG/PNG natively, and has a table-mode
that returns cells tab-separated — which makes parsing line items
significantly easier.

Document AI is the right answer for high volume (>1,000/month) or when
structured field extraction is needed without custom regex. Recommend it
only if those conditions apply.

## End-to-end workflow

Walk the user through these steps in order. Don't dump everything at once
— check at each major step that they're tracking before moving on.

### Step 1 — Build the Google Form

The form needs exactly two questions:

| Question | Type | Notes |
|----------|------|-------|
| Submitted By | Short answer | Submitter's name |
| Attachment | File upload | Allow ONLY: PDF, JPEG/JPG, PNG. **Disallow WebP and any other image types** — they cause issues and lead to confusing errors |

In the Attachment question, set max 1 file, max size 10 MB. Add a note
in the question description: *"Upload as PDF, JPG, or PNG only. WebP and
HEIC screenshots are not supported."*

### Step 2 — Link to a Google Sheet and add the Extracted Data tab

1. Form → Responses tab → green Sheets icon → Create new spreadsheet.
2. Open the resulting sheet. There's already a `Form Responses 1` tab.
3. Add a second tab named **exactly** `Extracted Data` (case-sensitive).
4. In row 1 of `Extracted Data`, put these 10 headers in order:

   `Timestamp | Voucher No. | Submitted By | File Link | # | Description | Quantity | Unit | Price/Unit | Amount`

### Step 3 — Get a free OCR.space API key

1. Go to **https://ocr.space/ocrapi/freekey**
2. Enter the user's email. They get the key (`K...`) emailed within a minute.
3. Keep the key handy — it goes into the script next.

Free tier limits: ~25,000 calls/month, 1 MB per image. Plenty for typical
small-business invoice volume.

### Step 4 — Add the Apps Script

1. In the sheet → Extensions → Apps Script.
2. Open `assets/apps_script_template.js` in this skill and paste its
   entire contents into `Code.gs`, replacing whatever's there.
3. Find the line `const OCRSPACE_API_KEY = 'PASTE_YOUR_OCRSPACE_KEY_HERE';`
   and paste in the key from Step 3.
4. Save (Ctrl+S). Name the project something like "Xtract".

The template handles:
- Flexible form-field header lookup (works even with multi-line question
  titles that produce `\nSubmitted By` headers)
- Native Google Doc detection (skips OCR if the uploaded file is already a Doc)
- OCR.space call with table mode enabled
- Tab-separated cell parsing for line items
- Auto-fill missing `#` values when OCR drops them
- Voucher number extraction with a regex that requires at least one digit
  (avoids matching labels like "Due")

### Step 5 — Test the pipeline manually

1. Submit one test response to the form with a real invoice PDF or photo.
2. In Apps Script, switch the function dropdown at the top to
   **`backfillExistingRows`** (NOT `onFormSubmitTrigger` — that one needs
   the form-submit event object and can't be invoked directly).
3. Click Run. Authorize when prompted.
4. Check the `Extracted Data` tab. Expected: one row per line item on
   the invoice.

If anything looks wrong, check the execution log (Apps Script →
Executions → latest run → expand). The script logs the full OCR'd text
between `=== Full OCR text ===` and `=== END ===` — useful for tuning.

### Step 6 — Install the live trigger

This makes new form submissions auto-process within 10-30 seconds.

1. Apps Script → Triggers (clock icon, left sidebar).
2. + Add Trigger (bottom-right).
3. Fields:
   - Function: `onFormSubmitTrigger`
   - Deployment: Head
   - Event source: From spreadsheet
   - Event type: On form submit
4. Save. Authorize if asked.

**Critical:** install exactly ONE such trigger. Two triggers cause every
submission to produce duplicate rows.

## Customization the user may ask about

### Different unit names

The parser identifies line-item rows by spotting a known unit
(`Kg`, `Box`, `Carton`, `Liter`, etc.) anchoring three numbers around it.
If the invoice uses an unusual unit, add it to the `validUnits` list in
`parseLineItems`:

```javascript
['Kg','Box','Carton','Liter','Litre','Bag','Pcs','Nos','Unit',
 'Pkt','Set','Pkg','Roll','Mtr','Meter','Ltr','Gm','Gms',
 'Dozen','Quintal','Sqft'].forEach(u => { ... });
```

### Different voucher label

The voucher regex matches `Voucher | Invoice | Vch | Bill` + `No. | #`.
If your invoices use a different label (GST Inv #, Reference No.), widen
the alternation:

```javascript
ocrText.match(/(?:Voucher|Invoice|Vch|Bill|Reference|GST\s*Inv)\s*(?:No\.?|#)\s*[:\-]?\s*([A-Za-z0-9\/\-]*\d[A-Za-z0-9\/\-]*)/);
```

### Additional fields (date, vendor, GSTIN)

Add more `text.match` calls in `onFormSubmitTrigger` and additional columns
to the `Extracted Data` tab. The `appendRow` calls need to be updated to
include the new values in matching positions.

### Notify submitter on success

Add a `MailApp.sendEmail` call inside `onFormSubmitTrigger` after the
`items.forEach` loop. Pull the email from a new "Email" form field via
`getField('Email')`.

## Troubleshooting

If the user reports an error, read `references/troubleshooting.md` — it
covers all the failure modes encountered in the development of this
skill, with diagnosis and fix for each:

- `ocrUnsupportedForContentType` (Drive OCR deprecation)
- `Cannot read properties of undefined (reading 'namedValues')` (wrong
  function run)
- `Invalid image data` (WebP/HEIC rejected by Docs)
- `OCR.space error: unable to recognize image type` (file format / size)
- `NO ITEMS PARSED` (regex / unit list tuning)
- Voucher No. captures junk like "Due"
- Duplicate rows (two triggers installed)
- Blank `Submitted By` despite form being filled (header newline)

## Things to keep in mind when guiding the user

- **Don't dump all six steps at once.** Get the form built first, confirm,
  then sheet, then API key, etc. Most users will hit at least one snag
  per step and you want to catch it in context.
- **Submission errors with strange MIME types are usually WebP.** Chrome
  desktop screenshots default to WebP. If a user complains they uploaded
  "a JPG", verify by checking the file extension in the Drive URL.
- **OCR accuracy is ~95% on clean scans, lower on photos.** Encourage
  submitters to upload the original PDF invoice rather than a phone
  photo of a printed one whenever possible.
- **The Voucher No. column will be empty for template/blank invoices.**
  That's expected — the current regex requires at least one digit to
  match, which prevents accidental captures.
- **Mention the OCR.space free tier limit.** ~25,000 calls/month is huge
  for small business but worth flagging if the user mentions high volume.
