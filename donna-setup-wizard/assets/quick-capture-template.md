---
name: quick-capture-daily-sync
description: >
  Runs on a daily schedule to move new WhatsApp messages from your capture
  chat into your Quick Capture Google Sheet, so they land as sortable task
  rows before you open your morning brief. REQUIRES SETUP — fill in the
  SETUP block below (your sheet ID, capture chat name, and run time) before
  first use.
---

# Skill: Quick Capture — Daily Sync

## ⚙️ SETUP — fill this in before first use
- Spreadsheet ID: `{{QUICK_CAPTURE_SHEET_ID}}`
- Source WhatsApp chat: `{{CAPTURE_CHAT_NAME}}` (e.g. a private chat you send
  yourself notes and voice memos in — sometimes called a "Me" chat)
- Preferred run time: `{{RUN_TIME}}` `{{YOUR_TIMEZONE}}` (e.g. "6:00 AM IST")

## Purpose
Every morning at {{RUN_TIME}} {{YOUR_TIMEZONE}}, move new messages from the
"{{CAPTURE_CHAT_NAME}}" WhatsApp chat into the Google Sheet **Quick Capture**,
so they become sortable task rows.

## Target sheet
- Spreadsheet name: **Quick Capture**
- Spreadsheet ID: `{{QUICK_CAPTURE_SHEET_ID}}`
- Tab: **Capture**
- Write ONLY into columns A, B, C:
  - A `id` = the WhatsApp message ID
  - B `captured_at` = the message timestamp (ISO 8601, e.g. 2026-06-29T03:14:01.000Z)
  - C `raw_text` = the message text
- Do NOT touch columns D onward (type, important, urgent, delegated, owner,
  status, done_at, due, notes). Those are filled in by hand by the sheet's
  owner. Leave blank.

## Row Hygiene
Before appending, check for large gaps of empty rows followed by isolated data at the bottom. If found, consolidate all data upward to eliminate empty gaps and ensure new appends land immediately after the last row of text.

## The one rule that matters: dedup on message ID
Before appending, read column A of the Capture tab and collect every message
ID already present. Append a message ONLY if its ID is NOT already in that list.
Never append a message ID that already exists. This prevents duplicate rows
if the sync runs twice or a day overlaps.

## What to pull
- Source: the "{{CAPTURE_CHAT_NAME}}" chat only.
- Window: messages since the last successful sync. If unknown, pull the
  previous calendar day (on Monday, cover Fri–Sun). Dedup handles any overlap.

## Do NOT
- Do NOT create a new spreadsheet. Always append to the existing "Quick Capture".
- Do NOT reorder or rename columns.
- Do NOT summarize, edit, or reclassify the message text — append it verbatim.

## Schedule
Run automatically each morning around {{RUN_TIME}} {{YOUR_TIMEZONE}}, so rows
are ready before you open your morning brief. Confirm the scheduled run is
enabled.
