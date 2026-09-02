# The Write Path

Read this when building or changing the ingest side. Every section is one
decision: what to do, what it cost when it was done the other way, and the exact
code. Code is from `template/main.py`, which passed all four harnesses on
2026-09-02.

---

## 0. The contract with the phone

The route returns 200 when — and only when — the row is on local disk with
`fsync` complete. Not when it is in memory, not when Google has it.

```python
with wal_lock:
    with open(WAL_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
        f.flush()
        os.fsync(f.fileno())
```

- `flush()` moves it from Python's buffer to the OS. `fsync()` moves it from the
  OS cache to the platter/flash. Without `fsync`, a power cut loses the last few
  seconds even though the route returned 200.
- The route is a plain `def`. FastAPI runs `def` routes in a threadpool; an
  `async def` route runs on the event loop, and `fsync` blocks it — every other
  phone waits for this one's disk.
- `wal_lock` is the same lock the daemon takes to rotate. That is the whole
  concurrency design: one lock, two holders, a few milliseconds each.

## 1. Rotate, never truncate

The blueprint did this:

```python
lines = open(WAL).readlines()          # t = 0
batch_write_to_sheets(rows)            # t = 0 .. 1.5 s (or 122 s under retry)
open(WAL, "w").close()                 # t = 1.5 s: truncates EVERYTHING, including
                                       # every row appended between t=0 and now
```

Measured with a 1.5 s fake Sheets call and 20 submits over 2 s: 6 landed, 14
gone, 0 queued. All 20 had returned 200. The shipped version:

```python
def _drain_once():
    if not os.path.exists(PROCESSING_FILE):
        with wal_lock:
            if os.path.exists(WAL_FILE) and os.path.getsize(WAL_FILE) > 0:
                os.replace(WAL_FILE, PROCESSING_FILE)
    if not os.path.exists(PROCESSING_FILE):
        return
    # ... read PROCESSING_FILE, send, then:
    os.remove(PROCESSING_FILE)
```

- `os.replace` overwrites on every platform (unlike `os.rename` on Windows), but
  the `exists` guard means it never clobbers an in-flight batch.
- New submits during the send go to a **fresh** `wal.jsonl` the daemon is not
  looking at. Nothing the daemon does can touch them.
- Windows: `os.replace` on a file another handle has open raises
  `PermissionError`. The lock makes that impossible in one process. This is one
  reason the design is single-process.

## 2. The daemon loop

```python
def daemon_loop():
    while True:
        beat()
        try:
            _drain_once()
        except Exception as e:
            health["last_error"] = f"{now_iso()} {e!r}"
            print(f"[wal] flush failed, will retry: {e!r}")
        time.sleep(FLUSH_INTERVAL)
```

- The `try/except` wraps the **whole** body. An unguarded exception kills the
  thread; the app keeps returning 200; the WAL grows; the Sheet stays empty; no
  one finds out until they open the Sheet. That is the worst failure mode this
  app has, and it is silent.
- `FLUSH_INTERVAL = 5` is the batching window. Five foremen in two seconds
  become one request.

## 3. Retry: what is in the ladder and what is not

```python
@retry(
    stop=stop_after_attempt(7),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    retry=retry_if_exception_type((gspread.exceptions.APIError,
                                   requests.exceptions.RequestException)),
    before_sleep=lambda retry_state: beat(),
    reraise=True,
)
def batch_write_to_sheets(rows):
    worksheet().append_rows(rows, value_input_option="RAW")
```

- `APIError` covers 429 and 5xx from Google.
- `requests.exceptions.RequestException` covers `ConnectionError` (dead cell
  tower, DNS), `Timeout`, and `SSLError`. The blueprint retried on
  `google.auth.exceptions.TransportError`, which gspread does not raise for a
  dropped connection — so a network drop fell through to the outer loop by
  accident and the ladder was dead code for the case it was written for.
- `before_sleep=beat` keeps the heartbeat fresh during a legitimate backoff so
  `/health` does not call a retry "stuck".
- `reraise=True` so the outer loop sees the real exception, not `RetryError`.
- Waits: 2, 4, 8, 16, 32, 60 = 122 s across seven attempts, plus up to
  7 × `REQUEST_TIMEOUT`. After that the outer loop sleeps `FLUSH_INTERVAL` and
  the ladder starts again from 2 s. Under a sustained outage that is one ladder
  every ~2.5 minutes, forever. Correct: never give up, never hammer.

## 4. Timeout — the default is forever

```python
REQUEST_TIMEOUT = 30
gc = gspread.service_account(filename=CRED_PATH)
gc.set_timeout(REQUEST_TIMEOUT)
```

`requests` default timeout is `None`. A half-open socket — accepted, never
answered, common on weak rural signal — blocks the daemon thread indefinitely.
The thread is alive. `/health` said alive. Nothing landed.

Verified against the installed package, not the docs: gspread 6.2.1
`client.py:55 set_timeout` → `http_client.py:93` → `self.timeout` →
`http_client.py:122 timeout=self.timeout` on the session request. If gspread's
internals move, re-trace it; do not assume.

## 5. Health is progress, not liveness

```python
def beat():
    health["last_beat"] = time.monotonic()

@app.get("/health")
def health_check():
    age = None if health["last_beat"] is None else round(time.monotonic() - health["last_beat"], 1)
    return {
        "daemon_alive": bool(_daemon_thread and _daemon_thread.is_alive()),
        "daemon_stuck": age is None or age > DAEMON_STALE_AFTER,
        "seconds_since_last_beat": age,
        "queued": count(WAL_FILE) + count(PROCESSING_FILE),
        "quarantined": count(QUARANTINE_FILE),
        "last_ok": health["last_ok"],
        "last_error": health["last_error"],
    }
```

- `beat()` is called at the top of every tick, in `lifespan` before the thread
  starts, and in tenacity's `before_sleep`. The longest legitimate gap is one
  timed-out attempt plus one max wait: 30 + 60 s.
- `DAEMON_STALE_AFTER = 120`: 30 + 60 + 5 (tick) + 25 slack. Set it lower and a
  real retry reads as stuck; higher and a real hang takes longer to show.
- `queued` counts lines in both files. `queued > 0` for minutes with
  `last_ok` not advancing is the field alarm. `last_ok` still shows the last
  success while stuck — that is correct: "it last worked at X, it has been
  stuck for Y".
- The count functions read files on every `/health` call. At 15 KB a day that
  is free. Do not cache it.

## 6. One daemon, enforced

```python
DAEMON_MUTEX_PORT = 49177

def acquire_singleton_or_die():
    global _daemon_mutex
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", DAEMON_MUTEX_PORT))
    except OSError:
        raise SystemExit("Another crib-tracker process already owns the WAL daemon. "
                         "Run exactly one worker (uvicorn --workers 1).")
    _daemon_mutex = s     # keep the reference; GC would close the socket
```

- Cross-platform, no `fcntl`/`msvcrt`, no lock-file staleness problem (a
  crashed process releases the port; a stale lock file does not release itself).
- `uvicorn --workers 2` or gunicorn: worker 2 exits loudly and keeps exiting.
  That is the point. Two daemons on one WAL means every batch lands twice.
- Consequence for tests: two harnesses that both start the app under
  `TestClient` cannot run in parallel. Run them sequentially.
- `if __name__ == "__main__": uvicorn.run("main:app", workers=1)` so the
  default way of starting it is the safe way.

## 7. RAW, not USER_ENTERED

`USER_ENTERED` lets the Sheet parse each cell as if typed: `0045` → `45`,
`1E5` → `100000`, `3/4` → a date. A barcode is a string. `RAW` stores what was
sent. The cost: the timestamp column is a string too, so a pivot by day needs
`LEFT(ts_local, 10)`. Cheap. Losing a leading zero on a tool ID is not.

## 8. Identity and dedup

```python
event = {
    "event_id": uuid.uuid4().hex,
    "ts_utc": now.isoformat(timespec="seconds"),
    "ts_local": now.astimezone(SITE_TZ).strftime("%Y-%m-%d %H:%M:%S"),
    "worker": worker, "tool": tool, "action": action,
}
```

- The id is minted at accept time, so a replay carries the same id. Two genuine
  events one second apart carry different ids. `=UNIQUE(Sheet1!A2:F)` as the
  pivot source is exactly-once.
- `ts_local` needs `zoneinfo`; on Windows that needs the `tzdata` package. It is
  in requirements. Linux ignores it.

### 8a. Content-hash keys — when the device supplies the timestamp

A biometric device or a barcode gun that retries until it gets 200 will resend
the same punch after a restart. A uuid minted on accept makes that two rows with
two ids, and `UNIQUE()` cannot tell. Key on the content instead:

```python
key = hashlib.sha1(f"{employee_id}|{device_id}|{punched_at}".encode()).hexdigest()
```

Same finger, same device, same second collapses to one row **by design** — say
so to the owner before someone tests it. Use the uuid when the server mints the
time (a phone form: a double-tap is genuinely two submits and the UI guard is
the fix); use the hash when the writer supplies the time and may retry.

### 8b. Read-back exactly-once — the daemon owns it

The at-least-once design above pushes dedup to the Sheet. The alternative, from
the control run in `issues-log.md`, pulls it into the daemon:

```
known  = set(sheet.col_values(KEY_COL)[1:])       # at startup, after a settle delay,
                                                  # and after ANY failed/ambiguous call
pending = [r for r in journal if r.key not in known]
append_rows(pending); known |= {r.key for r in pending}
truncate the journal only if every line in it is in known   # under the request lock
```

- **Settle delay** (≈3 s) before the read: an `append_rows` sent by the previous
  life, killed mid-request, may still be landing at Google.
- **Any exception is "outcome unknown"**: forget `known`, back off, re-read,
  retry. Never retry blind.
- **The residual window**: Google lands a batch *after* the resync read. The
  batch is re-appended. The control's harness proves this with a delayed-apply
  fake at 10 s > settle 3 s and asserts that the duplicate detector **fires** —
  a detector that has never fired is not known to work.
- **Cost**: one column read per restart or failure (50k keys/year reads in
  under two seconds), and the truncate-under-lock rule becomes "truncate only
  when everything in the file is known" — which is the same truncate race as
  `failure-catalogue` #1, closed by the condition rather than by renaming.
- **When**: the owner reads the raw tab, or the devices retry blind, or nobody
  will maintain a pivot. Otherwise the uuid + `UNIQUE()` design is fewer moving
  parts and has no settle window.

## 9. Torn lines

```python
try:
    batch.append(json.loads(line))
except json.JSONDecodeError:
    bad.append(line)
...
if bad:
    with open(QUARANTINE_FILE, "a", encoding="utf-8") as q:
        for line in bad:
            q.write(line + "\n")
```

A torn line is a write the power cut interrupted — its `fsync` never completed,
so its phone never saw 200. It is not a lie to a foreman. It is still data on
disk, and the blueprint dropped it in two moves: `continue` past it, then
truncate the file it was in. Quarantine costs four lines and `/health` reports
the count.

**First fix of this got it wrong too:** `break` on the bad line, send the good
batch, `os.remove(PROCESSING_FILE)` — which deleted the torn line with it. Case C
of the crash harness caught it. A "keep it" claim needs a test that reads the
kept thing back.

## 10. Chunking and its interaction with at-least-once

```python
for i in range(0, len(rows), MAX_ROWS_PER_CALL):
    batch_write_to_sheets(rows[i:i + MAX_ROWS_PER_CALL])
```

If chunk 2 fails after chunk 1 landed, the whole `.processing` file stays and
chunk 1 is replayed next tick. That is duplicates, not loss, and only when more
than 500 rows are queued — which at office scale means the daemon was dead for
days. Rewriting the file with the remainder would be correct and is not worth
the code. Note it; do not build it.

## 11. Build the client once

```python
_ws = None
def worksheet():
    global _ws
    if _ws is None:
        gc = gspread.service_account(filename=CRED_PATH)
        gc.set_timeout(REQUEST_TIMEOUT)
        _ws = gc.open_by_key(SHEET_ID).sheet1
    return _ws
```

The blueprint called `gspread.service_account()` inside the retried function: a
JWT signing and OAuth token exchange on every attempt, and an auth failure
indistinguishable from an API failure. google-auth refreshes the token itself.
On any exception in the send, set `_ws = None` so a broken client is rebuilt
next tick rather than reused forever.

## 12. Startup, and the things that stop it starting

- `Form(...)` requires `python-multipart`. Missing → `RuntimeError: Form data
  requires "python-multipart" to be installed` **at import**. The blueprint's
  requirements.txt did not have it; the app did not boot. Prove boot in an empty
  venv from the exact requirements file.
- `@app.on_event("startup")` is deprecated (FastAPI 0.141 warns). Use
  `lifespan`:

```python
@asynccontextmanager
async def lifespan(app):
    acquire_singleton_or_die()
    beat()
    _daemon_thread = threading.Thread(target=daemon_loop, daemon=True, name="wal-daemon")
    _daemon_thread.start()
    yield
app = FastAPI(lifespan=lifespan)
```

- `SHEET_ID = os.environ["SHEET_ID"]` — crash at boot if unset, not at 6 AM.
- `datetime.utcnow()` is deprecated; `datetime.now(timezone.utc)`.

## 13. Env contract

| Var | Required | Default | Meaning |
|---|---|---|---|
| `SHEET_ID` | yes | — | the spreadsheet key |
| `GOOGLE_APPLICATION_CREDENTIALS` | no | `service-account.json` | path to the key file; **gitignored** |
| `SITE_TZ` | no | `UTC` | e.g. `Asia/Kolkata`, for `ts_local` |
| `FOREMEN` | no | `Mike,Sarah,Dave` | comma list; becomes the dropdown and the server-side allowlist |
| `APP_PIN` | no | unset | shared site PIN; unset = no PIN check |

## 14. The phone side, in gloves

- Buttons ≥ 96 px tall, 26 px bold text, red for OUT, green for IN.
- `<input type="text" inputmode="numeric">` for the barcode: numeric keypad,
  letters still possible.
- Remember the foreman in `localStorage` — one less tap every time.
- PIN: `prompt()` once per phone, stored in `localStorage`, sent as a hidden
  field. Threat model is a bored labourer, not an attacker.
- Double-tap guard: disable the buttons in a `setTimeout(…, 0)` inside the
  submit handler. Disabling synchronously removes the clicked button's
  `name=value` from the POST and the action arrives empty.
- Echo the result at 40 px: `CHECK OUT / Tool 1045 / Mike · 06:02`. A foreman
  cannot tell `1045` from `10455` from a green "Logged!".
