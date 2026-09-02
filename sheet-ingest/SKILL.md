---
name: sheet-ingest
description: >-
  Use when a Google Sheet is the only datastore and more than one person or device
  writes rows into it through an app — phones logging tool checkouts, punches,
  deliveries, field readings, form submissions — and a row must survive the app
  being killed mid-write, a dead cell connection, or a Sheets API 429. Also use to
  PROVE such an app instead of describing its tests: "kill it mid-write and the
  row still lands", "did we lose rows at shift start", "exactly once vs
  at-least-once", "the test plan is narrated", "is the harness testing the real
  file". Trigger on gspread, append_rows, values.append, service account, WAL,
  wal.jsonl, "rows went missing", "returned 200 but nothing in the Sheet",
  "sheet as database", fsync. Do NOT use to decide whether a Sheet should be the
  store at all (system-design first), for Apps Script-only writes
  (gas-dashboard-builder), for .xlsx files, or when a real database with a
  UNIQUE constraint already sits in front.
---

# Sheet Ingest

Get rows from many phones into one Google Sheet without losing any, and prove it.

> **Scope and limits.** Built and measured on 2026-09-02 against `~/crib-tracker`
> (FastAPI + gspread, Python 3.14, Windows 11 dev box, Linux target). Office scale:
> 12 writers, worst case 5 at once, ~100 rows a day. Every number below was
> executed, not estimated — the harness in `reference/template/` is the evidence.
> **Never yet run against a live Google Sheet**; see `issues-log.md`. Do not scale
> this up: at 1,000 rows a minute the answer is a database, and `system-design`
> will say so.

---

## The one idea

**A row is safe when it is fsynced on local disk before the phone sees 200 — not
when Google says so. And a test you described is a prediction, not a result.**

Everything else follows from those two sentences. The first one makes the app
fast and crash-safe. The second one is why the first blueprint of this app shipped
with a bug that destroyed 14 of 20 rows at shift start while every one of them
returned a green "Logged!".

## The three questions — ask them before reading anything else

1. **Submitted − landed − still queued = ?** Anything but zero is loss. Count
   it. Do not reason about it.
2. **Executed or described?** For every test in the plan, one word each. Only
   executed counts.
3. **Which layer owns "exactly once"?** The daemon gives at-least-once. Exactly-
   once is either a dedup key with `UNIQUE()` in the Sheet, or a read-back of the
   Sheet's key column before every write. Say which, and what it costs.

Honest calibration, from `issues-log.md`: a fresh agent given only these three
questions and a sharp crash oracle produced a correct write path **without this
skill** — and beat it in four places. The blueprint that lost 14 rows had none of
the three. The questions are the leverage. The rest of this skill is the measured
answers, the passing harness, and the catalogue for reviewing a design that
arrives already written, so the weekend is not spent rebuilding them.

## When to use

- A Sheet is the only store and the owner will not add a database. Foremen,
  drivers, site staff, on phones, in gloves, on cell data.
- More than one writer at the same moment. Five at 6:00 AM is enough to matter.
- The owner's Done criterion contains "kill it", "restart", "exactly once",
  "never lose a row", or "what if the internet drops".
- Something like this already exists and rows are going missing, arriving twice,
  or the Sheet sits empty while the app reports success.

**Do not use** when a real database is in front of the Sheet (its UNIQUE
constraint is the dedup, see VKSG Attendance T501's D1 design), when only one
person writes (a form to the Sheet is fine), or when the write is Apps Script
inside the Sheet itself (`gas-dashboard-builder`). Run `shape-first` for the
appetite and `system-design` for the store decision before reaching for this.

## The shape

```
phone --POST /log--> fsync one JSON line to wal.jsonl --> 200 OK, ~5 ms
                                   |
     one daemon thread, every FLUSH_INTERVAL seconds:
       rename wal.jsonl -> wal.jsonl.processing   (under a lock the route holds too)
       batch the .processing file to Sheets       (one append_rows call per 500 rows)
       delete .processing ONLY after Google says 200
       unparseable lines -> wal.quarantine, never dropped
```

Single process. Single daemon. The Sheet is the store; the WAL is a buffer that
is empty 99% of the day. Delivery is **at-least-once**; every row carries a uuid
`event_id`, and `=UNIQUE(Sheet1!A2:F)` in the Sheet is the whole dedup story.

## The decisions — each one was a bug before it was a rule

| # | Decision | Do this | Because (measured) | Proven by |
|---|---|---|---|---|
| 1 | Accept a row | `open(WAL,"a")`, write, `flush()`, `os.fsync()`, then 200 | Google round trip is 0.4–5 s on site; a foreman in gloves does not wait; if Google is down the row still exists | `smoke_test` "durable on disk" |
| 2 | Clear the WAL | **Rename** to `.processing` under `threading.Lock`; delete after 200 | Truncating after a slow write wipes every row appended during it: **14 of 20 lost** | `wal_repro.py blueprint` vs `fixed` |
| 3 | The route | `def`, not `async def` | `fsync` is a blocking syscall; on an async route it stalls every other phone's request | read: FastAPI runs `def` routes in a threadpool |
| 4 | Retry set | `APIError` **and** `requests.RequestException` | A dropped cell connection is a `ConnectionError`, not an `APIError`; it was outside the ladder | `failure-catalogue` #6 |
| 5 | Timeout | `gc.set_timeout(30)` | `requests` default is `None`; a half-open socket blocks the daemon forever | `crash_test` Case D |
| 6 | Health | Progress heartbeat, `daemon_stuck = age > timeout + max_wait + tick` | `thread.is_alive()` is true while blocked in a socket read | `crash_test` Case D |
| 7 | One daemon | Bind a localhost socket at startup; second process gets `SystemExit` | `workers=1` in a comment is not enforced; two daemons duplicate every batch | `smoke_test` check 18, real child process |
| 8 | Value input | `RAW`, not `USER_ENTERED` | Tool ID `0045` became `45`; `1E5` becomes `100000` | `smoke_test` "leading zero kept" |
| 9 | Identity | uuid4 `event_id` when the server mints the time; a content hash (`sha1(who|device|when)`) when the device supplies it and retries | Replays after a crash are exact duplicates; `UNIQUE()` collapses them. A retrying device must collapse too | `crash_test` Case B |
| 10 | Torn lines | Append to `wal.quarantine`; carry on | `except JSONDecodeError: continue` then truncate = silently dropped | `crash_test` Case C |
| 11 | Client | Build gspread once, reset to `None` on failure | Per-retry `service_account()` re-does the OAuth exchange on every attempt | read |
| 12 | Boot | `python-multipart` in requirements | `Form()` raises `RuntimeError` at import without it; the blueprint did not start | venv from the exact requirements.txt |
| 13 | Big backlog | Chunk at 500 rows per call | Daemon dead for a week = thousands of rows in one request | read |
| 14 | Time | ISO UTC string + a `ts_local` column | A raw log must not be reinterpreted by the Sheet's date parser; humans read local | — |

Full reasoning, code, and the threshold math: `reference/write-path.md`.

## What "done" must say

Write this sentence into the HANDOFF, because the owner will ask for "exactly
once" and the daemon cannot give it:

> Delivery is at-least-once. A crash between Google accepting a batch and the
> processing file being deleted replays that batch. Every row has an `event_id`;
> `=UNIQUE()` on the Sheet is exactly-once. Nothing is ever lost.

"Exactly once" is a property of the pivot, not of the daemon. Say so up front.

**The stronger alternative, when it is worth it:** read the Sheet's key column
back at startup and after every failed or ambiguous call, and append only
`journal keys − known keys`. The daemon then delivers exactly-once itself, at
the cost of one column read per restart/failure, a settle delay before the
read (an append from the previous life may still be landing), and one residual
window — Google landing a batch *after* the resync — that the harness must
prove it can detect. Choose it when the owner will read the raw tab without a
pivot, or when the devices retry blind. `reference/write-path.md` §8.

## Proving it — the four harnesses

All four import the **shipped** `main.py` and fake only Google. Nothing else is
substituted. Run them from the repo root; stop the app first (port 49177).

| Harness | What it does | Pass looks like |
|---|---|---|
| `wal_repro.py blueprint` | The original file under a 5-foreman shift, 1.5 s fake Sheets | **14 of 20 LOST** — the regression baseline; if this passes, the harness broke |
| `wal_repro.py fixed` | Same shift, shipped file | 20/20, 0 dupes, 0 lost |
| `crash_test.py` | Seeds the disk state a `kill -9` leaves at each crash point, then calls the real `_drain_once` | A exactly once · B 4 rows / 2 ids · C torn line quarantined · D `daemon_stuck: true` |
| `smoke_test.py` | TestClient, no credentials on purpose | 18/18; daemon survives a Google failure and says so; second process refused |

**The rules of a harness that proves something** (each one was violated once
before it became a rule — `reference/proving-it.md` has the incidents):

1. `importlib`-load the real file and drive it through `TestClient`. A
   hand-copied daemon is a mirror: it passes forever while `main.py` drifts.
2. Fake only the external boundary (`worksheet()`), nothing inside.
3. Faster ticks are a **harder** test, not an easier one — more contested
   rotations per second. Scale sleeps down, never up.
4. Simulate a crash by seeding the files it leaves behind, then start fresh.
   You cannot `kill -9` a thread; you can reproduce what it leaves. **Stronger,
   on Linux:** run the service as a subprocess and SIGKILL it at random instants
   during the burst, 30 iterations, with a fake Sheet that can kill-after-apply,
   delay-apply, and go dark on demand. Three assertions every time: no
   duplicates, nothing lost after its 200, no phantom rows.
5. A hang is a `threading.Event` that never sets. Assert on `/health`, not on logs.
6. Prove a guard can say NO with a real second process, not a second call.
7. Boot from the exact `requirements.txt` in an empty venv. "Imports fine here"
   proves nothing about there.
8. Every grep for a stale string needs a positive control. Zero matches is not
   absence. See `exit-zero-is-not-proof`.
9. Test rows go under `tests/run_*/`, never the repo root — the daemon would
   ship them to the real Sheet on first deploy.
10. **The harness needs its own positive control.** Keep a deliberately broken
    app (truncate-after-send, dedup set never re-read) and require the harness to
    FAIL it. A chaos run that has never reported a duplicate is not known to be
    able to.
11. **Assert the dangerous window was hit.** A kill test that never landed a
    SIGKILL between "Google accepted" and "we deleted the file" proves nothing.
    If the window did not fire, the run is INCONCLUSIVE — which counts as a
    failure, not a pass.
12. **Assert the mechanism, not just the outcome.** Count the calls: after an
    unknown outcome, `col_values` must have been called again. A design that
    got the right answer by luck passes an outcome-only test.

## Red flags — verbatim from the blueprint that lost 14 rows

These sentences appeared in a design that read as careful and was wrong:

- *"Duplicates are better than loss"* — said of code that lost data. Check that
  the code loses nothing **before** accepting duplicates as the trade-off.
- *"No complex locking required"* — one `threading.Lock` is not complex; its
  absence cost 70% of the rows.
- *"The `except JSONDecodeError` skips it and parses it on the next tick"* — it
  skipped it, then truncated it. Trace where the skipped thing goes.
- *"We will run uvicorn with exactly workers=1"* — stated in prose, enforced
  nowhere.
- *"This app is bulletproof"* — it did not boot.
- A test plan where every step is a sentence in the future tense. Ask of each
  test: **executed or described?** Only executed counts.
- A harness that "reproduces the daemon logic" instead of importing it.
- A health check that answers "is the thread alive" when the question is "is
  anything landing".
- Justifying the queue by API quota. Five submits in two seconds is five
  requests. The queue earns its place through latency and crash safety; the
  quota framing leads to over-engineering the next one.

## Sizing — office scale, not FAANG scale

- 12 writers × ~8 events a day ≈ 100 rows/day ≈ 15 KB/day of WAL. The file never
  needs rotating by size. Do not build that.
- One `append_rows` per tick regardless of submit rate: at a 5 s tick that is
  ≤ 12 requests/min against a per-user quota of 60 (`system-design`
  `reference/stack-ceilings.md` has the table). Quota is not the constraint.
- The retry ladder `stop_after_attempt(7)`, `wait_exponential(min=2, max=60)`
  holds a batch open for up to 122 s. Every decision above must survive that
  window — that is exactly when the truncate bug fires.
- `DAEMON_STALE_AFTER = REQUEST_TIMEOUT + max_wait + FLUSH_INTERVAL + slack`
  = 30 + 60 + 5 + 25 = 120 s. Lower and a legitimate retry reads as stuck.

## Deployment day — the two surfaces no local test reaches

1. Real Sheet: share with the service-account email as Editor; header row
   `event_id | ts_utc | ts_local | worker | tool | action`; submit one row; watch
   `/health` go `last_ok: <time>, queued: 0`. Until then nothing is proven about
   scopes, sharing, or the live API.
2. Real phone in gloves: 96 px buttons, `inputmode="numeric"`, remembered
   worker, double-tap guard (`setTimeout(…,0)` after submit — disabling the
   button synchronously drops its value from the POST).

## Reference

- `reference/write-path.md` — every decision with code and the why; FastAPI,
  Windows and gspread specifics; env contract; `/health` contract.
- `reference/proving-it.md` — harness architecture, the nine rules with their
  incidents, what each test asserts, reading the numbers.
- `reference/failure-catalogue.md` — 18 concrete failures: how each reads in
  review, what it actually does, the test that catches it, the fix.
- `reference/template/` — the passing implementation and harnesses, snapshot of
  `~/crib-tracker` at initial commit. The repo is the live instance.
- `issues-log.md` — where this skill's own advice was wrong, and what is still
  unverified.

Related: `system-design` (should this be a Sheet at all; quota table),
`shape-first` (appetite — this was a weekend), `proving-ground` (oracles and
failure atlas), `deep-solve` (when the fix did not hold), `app-forge` (the build).
