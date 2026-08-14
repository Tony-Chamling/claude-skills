# Stack Ceilings — the actual numbers

**Every figure here was read from the vendor's own documentation on 2026-08-14.**
Source URL is given for each block. Answer capacity questions from this file, not
from memory — quotas change without notice, and a confidently wrong ceiling is
worse than admitting you need to check.

When a number here turns out to be stale, correct it *and* log it in
`../issues-log.md` with the date. That's what keeps this file trustworthy.

---

## Google Apps Script

Source: <https://developers.google.com/apps-script/guides/services/quotas>

**The account type changes the answer by up to 4x — establish it first.** A script
owned by a personal Gmail account gets consumer quotas even if it operates on a
Workspace file. Ask which account owns the script before quoting a number.

| Limit | Consumer (gmail.com) | Google Workspace |
|---|---|---|
| Script runtime per execution | **6 minutes** | **6 minutes** |
| Custom function runtime | 30 seconds | 30 seconds |
| Triggers — total runtime/day | **90 minutes** | **6 hours** |
| URL Fetch calls/day | 20,000 | 100,000 |
| Email recipients/day | 100 | 1,500 |
| Simultaneous executions per user | 30 | 30 |

Quotas are per user and reset 24 hours after the first request. Google states
they "are subject to elimination, reduction, or change at any time, without notice."

**What actually bites, in order of frequency:**

1. **The 6-minute wall.** Identical on both account types — paying for Workspace
   does not buy a longer execution. The fix is chunking with a saved cursor
   (rung 3 of the "hits a limit" ladder), never optimisation alone.
2. **The 90-minute daily trigger budget on consumer accounts.** Fifteen
   six-minute runs and the day is over. This is the number that silently kills
   personal-account automations, usually presenting as "it just stopped running"
   with no error anywhere.
3. **Round trips, not quotas.** A script reading 800 rows cell-by-cell makes 800
   network calls. Batch into one `getValues()` / `setValues()` on a range and the
   same job typically drops from minutes to seconds. Check this *before* blaming
   any quota — it's the cause more often than the limits are.

## Google Sheets

Source: <https://support.google.com/drive/answer/37603>

| Limit | Value |
|---|---|
| Maximum cells per spreadsheet | **10,000,000** |
| Maximum columns | **18,278** (column ZZZ) |
| Characters per cell (Excel/CSV import) | 50,000 — cells above this are **removed** on conversion |

Same 10M cell limit applies to Excel and CSV imports. Google does not publish a
maximum tab count on this page — don't quote one.

**Read the cell limit correctly:** 10 million cells sounds enormous, and it is —
at 20 columns that's 500,000 rows. **You will hit responsiveness problems long
before the hard ceiling**, especially with volatile formulas (`NOW`, `TODAY`,
`RAND`, `INDIRECT`, `OFFSET`) or many `ARRAYFORMULA`/`QUERY` calls, because those
recalculate across the whole sheet on every edit. A sheet that feels sluggish at
20,000 rows is a formula problem, not a size problem — check for volatiles first.

**And the real ceiling isn't a number at all.** It's concurrent writers. See the
lost-update trap in SKILL.md — a Sheet stops being a safe store the moment two
people write the same row, regardless of how few rows it has.

## SQLite

Source: <https://www.sqlite.org/limits.html>

| Limit | Value |
|---|---|
| Maximum database size | **281 TB** theoretical; **~17.5 TB** at the default 4,096-byte page size |
| Maximum rows per table | 2⁶⁴ theoretical; **~2×10¹³ practical** |
| Maximum columns per table | **2,000** default (compile-time max 32,767) |
| Maximum string/BLOB length | **1,000,000,000 bytes** default (hard limit 2³¹−3) |
| Maximum tables in a schema | 4,294,967,294 |

**Translation: size is never your SQLite problem.** Any dataset this office
produces is a rounding error against these numbers. The genuine SQLite
constraints are operational, not dimensional:

- **One writer at a time.** In WAL mode you get one writer plus many concurrent
  readers; without WAL, writers block readers too. Fine for a single-server app;
  not a substitute for Postgres once two servers need to write.
- **It's a file.** Back it up like a file, and never put it on a network share or
  a synced folder (Drive, Dropbox, OneDrive) — file-locking over those breaks
  the guarantees and corrupts the database. This is the single most common way
  people lose a SQLite database.

## Browser storage

Source: <https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria>

| Store | Limit |
|---|---|
| `localStorage` | **5 MiB per origin** (within a 10 MiB Web Storage budget shared with `sessionStorage`) |
| `sessionStorage` | 5 MiB per origin |
| Origin storage — Chrome/Edge | up to **60% of total disk** |
| Origin storage — Firefox (best-effort) | smaller of 10% of disk or **10 GiB** |
| Origin storage — Safari (macOS 14+/iOS 17+) | ~60% of disk for browser apps; ~15% for WKWebView |

Exceeding Web Storage throws `QuotaExceededError` — catch it rather than letting
a save fail silently. `navigator.storage.estimate()` reports available space.

**The design consequence for the offline single-file apps** (PDFier, Prism,
Aayu, HR Letters): 5 MiB of `localStorage` is small — roughly a few hundred
records with text, and *nothing* with images, since base64 inflates binary by
~33%. Anything storing photos, PDFs or scans needs **IndexedDB**, where the
budget is measured in gigabytes rather than megabytes. Reaching for
`localStorage` because it's simpler is the standard way these apps hit a wall at
about the fiftieth saved item.

## Supabase

Source: <https://supabase.com/pricing>

| | Free | Pro (from **$25/mo**) |
|---|---|---|
| Database size | **500 MB** | 8 GB included, then $0.125/GB |
| Monthly active users | 50,000 | 100,000, then $0.00325 each |
| File storage | 1 GB | 100 GB, then $0.0213/GB |
| Egress | 5 GB | 250 GB, then $0.09/GB |
| Backups | — | Daily, retained 7 days |
| Log retention | — | 7 days |

**The Free-tier trap that matters most: projects pause after 1 week of
inactivity.** For an internal tool used sporadically — a quarterly compliance
form, a seasonal HR flow — this means it is reliably dead exactly when someone
finally needs it. Either keep it warm deliberately or budget for Pro. The 500 MB
ceiling is rarely the binding constraint; the pause almost always is.

Note also that Free has **no backups**. Any data you would be upset to lose does
not belong on the free tier without your own export routine.

## GitHub Pages

Source: <https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits>

| Limit | Value |
|---|---|
| Published site size | **1 GB** |
| Bandwidth | **100 GB/month** (soft) |
| Builds | **10 per hour** (soft) — does not apply to custom GitHub Actions workflows |
| Build timeout | 10 minutes |
| Source repo | 1 GB recommended |

Soft limits mean GitHub contacts you rather than cutting you off. For a brochure
site and job portal these numbers are effectively unlimited — 100 GB/month is
hundreds of thousands of page views. **GitHub Pages will not be the reason the
site has a problem.**

## Netlify — NOT VERIFIED

Checked <https://www.netlify.com/pricing/> on 2026-08-14: Netlify has moved to a
**credit-based model**. Free tier shows a "300 credit limit"; Personal is
$9/month for 1,000 credits. The pricing page **no longer publishes** the
bandwidth, build-minute, site-count or function-invocation figures that the old
plans quoted, and it does not show how credits convert to those resources.

**Do not quote the old "100 GB bandwidth / 300 build minutes" numbers — that
model is gone.** If a Netlify capacity question comes up, read the current
pricing and docs at that moment. Recording the gap honestly is better than
carrying a stale figure that gets trusted.

---

## Quick triage

| Symptom | Most likely cause | Check first |
|---|---|---|
| Apps Script "exceeded maximum execution time" | 6-min wall | Are you reading cell-by-cell instead of by range? |
| Automation silently stopped, no error | 90-min/day trigger budget (consumer account) | Which account owns the script? |
| Sheet sluggish, only ~20k rows | Volatile formulas recalculating | `NOW`, `TODAY`, `RAND`, `INDIRECT`, `OFFSET`, wide `ARRAYFORMULA` |
| Someone's edit vanished | Lost update, concurrent writers | Is anything writing whole rows/sheets instead of single cells? |
| Offline app fails saving ~50th item | 5 MiB `localStorage` | Move to IndexedDB |
| Supabase app dead after a quiet spell | Free-tier 1-week pause | Project status in dashboard |
| SQLite file corrupted | On a synced/network folder | Move it to local disk |
