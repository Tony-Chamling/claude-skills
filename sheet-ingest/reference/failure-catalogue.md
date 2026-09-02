# Failure Catalogue

Eighteen concrete failures from one build. For each: how it reads in a code
review (usually fine), what it actually does, the test that catches it, and the
fix. Sources: the original blueprint (B), the first fix (F), the veteran pass
(V), the repo move (R). Severity: **loss** = rows destroyed, **stall** = nothing
lands while the app looks healthy, **boot** = does not start, **data** = wrong
values, **ux** = field usability.

---

## Loss

**1. Truncate after a slow write** (B) — *loss*
Reads as: "only clear the WAL after a successful write — if we crash before
this line the rows are safely re-written."
Does: `readlines()` at t=0, send for 1.5 s (or 122 s under retry), then
`open(WAL, "w")` truncates every row appended since t=0. 14 of 20 lost under a
5-foreman shift; all 20 had returned 200.
Caught by: `wal_repro.py blueprint`.
Fix: `os.replace(WAL, PROCESSING)` under a lock the route also holds; delete
`PROCESSING` after 200. `write-path.md` §1.

**2. Skip-then-truncate the torn line** (B) — *loss*
Reads as: "`except JSONDecodeError: continue` — skips it gracefully, parses it
on the next tick once the line finishes writing."
Does: skips it, then #1 truncates the file it was in. Nothing parses it later.
Caught by: `crash_test.py` Case C.
Fix: quarantine file. `write-path.md` §9.

**3. Keep the torn line, then delete its file** (F) — *loss*
Reads as: "`break` on the bad line so it stays in the WAL for the next tick."
Does: sends the good batch, then `os.remove(PROCESSING_FILE)` — the torn line
was in that file. Same outcome as #2 by a different route.
Caught by: `crash_test.py` Case C, asserting the torn text is readable
somewhere afterwards.
Fix: write `bad` lines to `wal.quarantine` before removing the processing file.

**4. Two daemons on one WAL** (B) — *duplication every batch*
Reads as: "we will run uvicorn with exactly `workers=1`."
Does: nothing — a comment. `--workers 2`, gunicorn, or a second manual start
gives two daemons rotating the same file; every batch lands twice.
Caught by: `smoke_test.py` check 18 (real child process).
Fix: bind a localhost socket at startup; `SystemExit` on `OSError`.
`write-path.md` §6.

## Stall

**5. `requests` timeout is None** (V) — *stall*
Reads as: fine — no timeout is mentioned anywhere, so nothing looks wrong.
Does: a half-open socket blocks `append_rows` forever. The daemon thread is
alive and will never tick again.
Caught by: `crash_test.py` Case D.
Fix: `gc.set_timeout(30)`. Trace it to the request call in the installed
gspread before trusting it. `write-path.md` §4.

**6. Thread-alive as health** (V) — *stall, invisible*
Reads as: `"daemon_alive": thread.is_alive()` — sensible.
Does: reports `true` while blocked in #5. `queued` frozen, `last_error` null.
Green.
Caught by: `crash_test.py` Case D — assert `daemon_alive` **and**
`daemon_stuck`.
Fix: progress heartbeat; `daemon_stuck = age > DAEMON_STALE_AFTER`.
`write-path.md` §5.

**7. Network drop outside the retry set** (B) — *stall until next tick, ladder
dead*
Reads as: "retries on 429 or network drop" —
`retry_if_exception_type((APIError, TransportError))`.
Does: gspread raises `requests.exceptions.ConnectionError` for a dropped
connection, not `google.auth.exceptions.TransportError`. The ladder never fires
for the case it names; the outer loop catches it by accident.
Caught by: reading. A harness could raise `ConnectionError` from the fake and
count attempts.
Fix: `requests.exceptions.RequestException` in the retry set.
`write-path.md` §3.

**8. Daemon body not fully guarded** (general)
Reads as: the Sheets call has a `try/except`, so failures are handled.
Does: any exception outside that block (`readlines` on a vanished file, a
`KeyError` on a malformed event) kills the thread. The app serves 200 forever;
the WAL grows; the Sheet stays empty.
Caught by: `smoke_test.py` — daemon must be alive **and not stuck** after a
forced failure.
Fix: `try/except` around the whole tick body; record `last_error`.
`write-path.md` §2.

**9. Per-attempt client construction** (B) — *slower retries, wrong error class*
Reads as: `gc = gspread.service_account(...)` inside the retried function —
tidy, self-contained.
Does: a JWT sign + OAuth token exchange on every attempt, and an auth failure
retried as if it were a 429.
Caught by: reading.
Fix: build once, reset to `None` on failure. `write-path.md` §11.

## Boot

**10. `python-multipart` missing** (B) — *boot*
Reads as: requirements.txt lists fastapi, uvicorn, gspread, tenacity,
google-auth, jinja2 — looks complete.
Does: `Form(...)` → `RuntimeError: Form data requires "python-multipart" to be
installed` at import. The app never starts.
Caught by: empty venv, `pip install -r`, `import main`.
Fix: add it. `write-path.md` §12.

**11. `SHEET_ID` defaulting to a placeholder** (B) — *boot deferred to 6 AM*
Reads as: `os.environ.get("SHEET_ID", "your_spreadsheet_id_here")` — friendly.
Does: boots fine, fails on the first flush with a 404 from Google.
Fix: `os.environ["SHEET_ID"]` — fail at boot.

**12. Deprecated `on_event` / `utcnow`** (B) — *warnings now, breakage later*
Caught by: `python -W error::DeprecationWarning -c "import main"`.
Fix: `lifespan`; `datetime.now(timezone.utc)`.

## Data

**13. `USER_ENTERED`** (B) — *data*
Reads as: the default everyone uses.
Does: `0045` → `45`; `1E5` → `100000`; `3/4` → a date.
Caught by: `smoke_test.py` "leading zero kept as string" (on the WAL side) — the
Sheet side is a deployment-day check.
Fix: `RAW`. `write-path.md` §7.

**14. Untrimmed input** (B) — *data*
Does: `" 1045 "` and `"1045"` are two tools in the pivot.
Fix: `tool.strip()`; reject empty.

**15. `async def` route with `fsync`** (B) — *latency for everyone*
Reads as: FastAPI, so `async def` — idiomatic.
Does: `fsync` blocks the event loop; five phones serialize on one disk write.
Caught by: reading; a load test would show p99 climbing with concurrency.
Fix: `def`. FastAPI runs it in a threadpool.

## UX in gloves

**16. Double submit** (B) — *duplicate rows*
Does: a glove tap that registers twice posts twice. Two rows, two ids, not
dedupable.
Fix: disable buttons in `setTimeout(…, 0)` after submit.

**17. Green "Logged!" with no echo** (B) — *ux*
Does: the foreman cannot tell whether `1045` or `10455` registered.
Fix: echo action, tool, worker, time at 40 px.

## Field, week one — from the control run, not yet observed here

**19. Clock skew on a no-NTP box** — *stall, silent*
Flaky internet often means no NTP. A skewed clock makes the service-account JWT
fail with `invalid_grant`; every flush fails; the journal grows; the devices see
nothing wrong.
Caught by: `/health` `queued > 0` for 10 minutes with `last_ok` not advancing;
`last_error` names `invalid_grant`.
Fix: `timedatectl set-ntp true`, and alert on the `/health` condition.

**20. A human sorts the tab** — *data, then duplicates or overwrite*
Someone sorts, inserts a column, renames the header. With read-back dedup the
key column moves and resync reads the wrong one; with a header check the
service overwrites `A1:F1`.
Fix: protect the ingest tab; give humans a second tab that references it.

**21. Devices that do not retry** — *"lost" in the owner's eyes, outside the contract*
A POST that died before its 200 (box rebooting, 1 s restart gap) was never
accepted. Correct, and the owner will still call it a lost punch.
Fix: confirm the devices queue and retry; `Restart=always, RestartSec=1`; say
the contract out loud: "accepted means 200 received".

**22. Disk full or SD-card death** — *nothing accepted, nothing lost, nobody punching*
`fsync` raises; the route returns 500; the WAL cannot grow.
Caught by: the same `/health` alert. Fix: it is a disk, replace it.

**23. Same person, same device, same second** — *by design, surprises people*
With content-hash keys these collapse to one row. State it before anyone tests it.

**24. The dedup read outgrows its own timeout** — *stall, on a delay fuse*
Only bites the read-back design (`write-path.md` §8b), and only after months.
200 rows/day ≈ 60k rows/year. The startup `col_values(1)` is fine at 60k; past
roughly 150k rows on a bad link it starts brushing the 30 s request timeout.
Then `_known` can never load, every tick fails, and the app that ran perfectly
for a year stalls permanently — with `queued` climbing and nothing lost.
Caught by: nothing in the harness. It is a calendar failure.
Fix: a fresh `SHEET_ID` each financial year, or key the read to a bounded
recent window. Write the rotation date in the HANDOFF.

**25. `.sheet1` moves** — *data, silent*
`gc.open_by_key(id).sheet1` is "the leftmost tab", not "the tab I meant".
Someone adds a tab to the left and every row lands in the wrong place.
Fix: `.worksheet("punches")` by name, and put the expected header in the code.

## Harness hygiene

**18. Test rows at the repo root** (R) — *fake data to the real Sheet*
Does: `smoke_test.py` left `wal.jsonl.processing` with two fake rows at the
root. Gitignored. On first real start the daemon ships them.
Caught by: `ls wal*` at the root after a test run, expect none.
Fix: every harness redirects `main.WAL_FILE` under `tests/run_*/`.

**Mirror harness** (V) — *false proof, not a bug in the app*
Does: a hand-copied `daemon_loop_fixed` proves the copy. `main.py` can drift
and the harness stays green.
Fix: `importlib`-load the shipped file. `proving-it.md` rule 1.

---

## Reasoning errors — right conclusion, wrong justification

These did not break the app. They would break the next one.

- **"The queue is for the 60 writes/min quota."** Five submits in two seconds is
  five requests. The queue earns its place through latency (0.4–5 s per round
  trip on site) and crash safety (Google down ≠ row lost). Quota framing pushes
  the next design toward complexity it does not need.
- **"Done = exactly once" next to "we chose at-least-once."** Both in one
  document. The daemon cannot give exactly-once; the Sheet-side `UNIQUE()` on an
  `event_id` can. Say which layer owns it.
- **"No complex locking required."** True — one lock is not complex. The
  sentence was used to justify zero locks.
