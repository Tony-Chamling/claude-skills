# THE ORIGINAL AS WRITTEN ON 2026-09-02. Kept only so "python tests/wal_repro.py blueprint" can reproduce the data loss. NEVER deploy this file.
import os
import json
import threading
import time
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import gspread
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from google.auth.exceptions import TransportError

# --- CONFIGURATION ---
SHEET_ID = os.environ.get("SHEET_ID", "your_spreadsheet_id_here")
CRED_PATH = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "service-account.json")
WAL_FILE = "wal.jsonl"

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- SHEET DAEMON LOGIC ---
@retry(
    stop=stop_after_attempt(7),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    retry=retry_if_exception_type((gspread.exceptions.APIError, TransportError))
)
def batch_write_to_sheets(rows):
    """Wrapped in truncated exponential backoff. Retries on 429 or network drop."""
    print(f"Attempting to write {len(rows)} rows to Sheets...")
    gc = gspread.service_account(filename=CRED_PATH)
    sh = gc.open_by_key(SHEET_ID)
    worksheet = sh.sheet1
    # One request to Google, regardless of row count.
    worksheet.append_rows(rows, value_input_option="USER_ENTERED")
    print(f"Success! Wrote {len(rows)} rows.")

def daemon_loop():
    """Background worker draining the WAL file."""
    while True:
        if not os.path.exists(WAL_FILE):
            time.sleep(2)
            continue

        with open(WAL_FILE, "r") as f:
            lines = f.readlines()

        if not lines:
            time.sleep(2)
            continue

        # Parse pending writes
        batch = []
        for line in lines:
            try:
                batch.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue # Skip corrupted lines

        # Prepare Sheets payload: [Timestamp, Worker, Tool, Action]
        sheets_payload = [[r["timestamp"], r["worker"], r["tool"], r["action"]] for r in batch]

        try:
            batch_write_to_sheets(sheets_payload)
            # CRITICAL: Only clear the WAL after a successful write
            # We open in 'w' to truncate. If we crash BEFORE this line,
            # the rows stay in WAL and will be safely re-written (duplicates are better than loss)
            with open(WAL_FILE, "w") as f:
                pass
        except Exception as e:
            print(f"Daemon write failed, will retry next loop. Error: {e}")

        time.sleep(5) # Buffer window for batching

# Start the singleton daemon on boot
@app.on_event("startup")
def startup_event():
    t = threading.Thread(target=daemon_loop, daemon=True)
    t.start()

# --- ROUTES ---
@app.get("/", response_class=HTMLResponse)
async def get_ui(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/log")
async def log_event(
    worker: str = Form(...),
    tool: str = Form(...),
    action: str = Form(...)
):
    event = {
        "timestamp": datetime.utcnow().isoformat(),
        "worker": worker,
        "tool": tool,
        "action": action
    }

    # 1. Write to Write-Ahead Log synchronously
    # 2. flush() and fsync() guarantee it hits the physical disk before we return 200 OK.
    with open(WAL_FILE, "a") as f:
        f.write(json.dumps(event) + "\n")
        f.flush()
        os.fsync(f.fileno())

    # UI handles success instantly. Sheets sync happens asynchronously.
    return HTMLResponse("<h2 style='color:green;'>Logged! Redirecting...</h2><script>setTimeout(()=>window.location='/', 1500)</script>")
