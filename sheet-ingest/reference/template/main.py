"""
Tool Crib Tracker — append-only checkout / check-in log, Google Sheet as the store.

Design (unchanged from the blueprint):
  HTTP route  -> fsync one JSON line to wal.jsonl -> 200 OK in milliseconds
  one daemon  -> batches the WAL to Sheets, deletes only after Google says 200

What changed and why — each one was reproduced before it was fixed:
  1. Rotate-under-lock instead of truncate.  Truncating after a slow write wiped
     every row appended DURING the write: 14 of 20 rows lost in a simulated
     5-foreman shift start. Now the WAL is renamed to a .processing file under a
     lock; new submits go to a fresh wal.jsonl and are never touched by the daemon.
  2. Torn lines are quarantined, not skipped-then-truncated.
  3. `def` not `async def` on the POST — fsync is a blocking syscall; on an
     async route it froze the event loop for every other foreman.
  4. gspread client is built once and reused, not per retry attempt.
  5. Network drops (requests ConnectionError) are now inside the retry ladder.
  6. value_input_option RAW — USER_ENTERED turned tool ID "0045" into 45.
  7. Singleton guard: a second process refuses to start the daemon.
  8. /health reports the real thread state and queue depth, not intent.
  9. python-multipart in requirements — without it the app does not boot.
 10. 30 s request timeout on every call to Google. requests' default is None: a
     half-open socket on weak cell signal would block the daemon forever.
 11. /health reports PROGRESS (seconds since the daemon last did anything), not
     just thread-alive — a thread blocked in a socket read is still alive.
"""

import html
import json
import os
import socket
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import gspread
import requests
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

# --- CONFIGURATION -----------------------------------------------------------
SHEET_ID = os.environ["SHEET_ID"]                       # crash at boot, not at 6 AM
CRED_PATH = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "service-account.json")
SITE_TZ = ZoneInfo(os.environ.get("SITE_TZ", "UTC"))    # e.g. Asia/Kolkata
FOREMEN = [n.strip() for n in os.environ.get("FOREMEN", "Mike,Sarah,Dave").split(",") if n.strip()]
APP_PIN = os.environ.get("APP_PIN", "").strip()         # empty = no PIN check

WAL_FILE = "wal.jsonl"
PROCESSING_FILE = "wal.jsonl.processing"
QUARANTINE_FILE = "wal.quarantine"
FLUSH_INTERVAL = 5          # seconds between daemon ticks
MAX_ROWS_PER_CALL = 500     # one append_rows call per chunk
REQUEST_TIMEOUT = 30        # seconds per HTTP call to Google; requests' default None hangs forever on a half-open socket
DAEMON_STALE_AFTER = 120    # > one timed-out attempt + tenacity's max wait (60) + a tick; beyond this /health says stuck
DAEMON_MUTEX_PORT = 49177   # localhost port used purely as a cross-platform mutex

wal_lock = threading.Lock()
health = {"last_ok": None, "last_error": None, "last_beat": None}


def beat():
    """Progress heartbeat. Thread-alive is not progress: a thread blocked in a socket read is alive."""
    health["last_beat"] = time.monotonic()
_daemon_thread = None
_daemon_mutex = None
_ws = None

templates = Jinja2Templates(directory="templates")


# --- SHEETS ------------------------------------------------------------------
def worksheet():
    """Build the gspread client once. google-auth refreshes the token itself."""
    global _ws
    if _ws is None:
        gc = gspread.service_account(filename=CRED_PATH)
        gc.set_timeout(REQUEST_TIMEOUT)     # gspread 6.x: flows to requests' timeout= on every call
        _ws = gc.open_by_key(SHEET_ID).sheet1
    return _ws


@retry(
    stop=stop_after_attempt(7),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    retry=retry_if_exception_type((gspread.exceptions.APIError, requests.exceptions.RequestException)),
    before_sleep=lambda retry_state: beat(),
    reraise=True,
)
def batch_write_to_sheets(rows):
    """One request to Google for the whole chunk. Retries 429s and dropped connections."""
    worksheet().append_rows(rows, value_input_option="RAW")


# --- DAEMON ------------------------------------------------------------------
def _drain_once():
    global _ws

    # Rotate: only when nothing is already in flight, and never while a route is appending.
    if not os.path.exists(PROCESSING_FILE):
        with wal_lock:
            if os.path.exists(WAL_FILE) and os.path.getsize(WAL_FILE) > 0:
                os.replace(WAL_FILE, PROCESSING_FILE)

    if not os.path.exists(PROCESSING_FILE):
        return

    with open(PROCESSING_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    batch, bad = [], []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            batch.append(json.loads(line))
        except json.JSONDecodeError:
            bad.append(line)

    if bad:
        with open(QUARANTINE_FILE, "a", encoding="utf-8") as q:
            for line in bad:
                q.write(line + "\n")
        print(f"[wal] QUARANTINED {len(bad)} unparseable line(s) -> {QUARANTINE_FILE}")

    if batch:
        rows = [[r["event_id"], r["ts_utc"], r["ts_local"], r["worker"], r["tool"], r["action"]] for r in batch]
        try:
            # If chunk 2 fails after chunk 1 succeeded, the whole file is replayed next
            # tick: at-least-once, duplicates carry the same event_id and dedupe in the Sheet.
            for i in range(0, len(rows), MAX_ROWS_PER_CALL):
                batch_write_to_sheets(rows[i:i + MAX_ROWS_PER_CALL])
        except Exception:
            _ws = None          # rebuild the client on the next attempt
            raise
        health["last_ok"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        health["last_error"] = None
        print(f"[wal] wrote {len(rows)} row(s) to Sheets")

    os.remove(PROCESSING_FILE)


def daemon_loop():
    while True:
        beat()
        try:
            _drain_once()
        except Exception as e:
            health["last_error"] = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {e!r}"
            print(f"[wal] flush failed, will retry: {e!r}")
        time.sleep(FLUSH_INTERVAL)


def acquire_singleton_or_die():
    """The whole design assumes exactly one daemon. A second process must refuse, loudly."""
    global _daemon_mutex
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", DAEMON_MUTEX_PORT))
    except OSError:
        raise SystemExit(
            "Another crib-tracker process already owns the WAL daemon. "
            "Run exactly one worker (uvicorn --workers 1)."
        )
    _daemon_mutex = s   # hold the reference so the socket stays bound for the process lifetime


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _daemon_thread
    acquire_singleton_or_die()
    beat()
    _daemon_thread = threading.Thread(target=daemon_loop, daemon=True, name="wal-daemon")
    _daemon_thread.start()
    yield


app = FastAPI(lifespan=lifespan)


# --- ROUTES ------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def get_ui(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"foremen": FOREMEN, "needs_pin": bool(APP_PIN)}
    )


@app.post("/log", response_class=HTMLResponse)
def log_event(                      # plain def: FastAPI runs it in a threadpool, fsync never blocks the loop
    worker: str = Form(...),
    tool: str = Form(...),
    action: str = Form(...),
    pin: str = Form(""),
):
    if APP_PIN and pin.strip() != APP_PIN:
        raise HTTPException(status_code=403, detail="Wrong PIN")
    if worker not in FOREMEN:
        raise HTTPException(status_code=400, detail="Unknown foreman")
    if action not in ("CHECK OUT", "CHECK IN"):
        raise HTTPException(status_code=400, detail="Unknown action")
    tool = tool.strip()
    if not tool:
        raise HTTPException(status_code=400, detail="Tool ID is empty")

    now = datetime.now(timezone.utc)
    event = {
        "event_id": uuid.uuid4().hex,
        "ts_utc": now.isoformat(timespec="seconds"),
        "ts_local": now.astimezone(SITE_TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "worker": worker,
        "tool": tool,
        "action": action,
    }

    with wal_lock:
        with open(WAL_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(event) + "\n")
            f.flush()
            os.fsync(f.fileno())

    colour = "#e53e3e" if action == "CHECK OUT" else "#38a169"
    return HTMLResponse(
        f"<body style='font-family:sans-serif;text-align:center;padding:40px 20px'>"
        f"<h1 style='color:{colour};font-size:44px;margin:0'>{html.escape(action)}</h1>"
        f"<h2 style='font-size:40px;margin:16px 0'>Tool {html.escape(tool)}</h2>"
        f"<h3 style='font-size:28px;color:#555;margin:0'>{html.escape(worker)} · {event['ts_local'][11:16]}</h3>"
        f"<script>setTimeout(()=>window.location='/',1500)</script></body>"
    )


@app.get("/health")
def health_check():
    def count(path):
        if not os.path.exists(path):
            return 0
        with open(path, encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())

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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, workers=1)
