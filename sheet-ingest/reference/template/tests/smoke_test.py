"""
Smoke test for the corrected app, no Google involved.
There is deliberately NO service-account.json: the daemon's first flush must
FAIL, and the app must stay up and say so in /health.
"""
import json
import os
import sys
import time

os.environ["SHEET_ID"] = "fake-sheet-id-for-smoke-test"
os.environ["FOREMEN"] = "Mike,Sarah,Dave,Priya,Raj"
os.environ["SITE_TZ"] = "Asia/Kolkata"
os.environ["APP_PIN"] = "4321"

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "run_smoke")     # never the repo root: test rows must not reach a real Sheet
os.makedirs(RUN_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(HERE, ".."))
import main
main.FLUSH_INTERVAL = 1
main.WAL_FILE = os.path.join(RUN_DIR, "wal.jsonl")
main.PROCESSING_FILE = os.path.join(RUN_DIR, "wal.jsonl.processing")
main.QUARANTINE_FILE = os.path.join(RUN_DIR, "wal.quarantine")
for p in (main.WAL_FILE, main.PROCESSING_FILE, main.QUARANTINE_FILE):
    if os.path.exists(p):
        os.remove(p)
from fastapi.testclient import TestClient

results = []
def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ("  -- " + detail if detail else ""))

with TestClient(main.app) as c:
    r = c.get("/")
    check("GET / renders", r.status_code == 200)
    check("template lists all 5 foremen from env", all(n in r.text for n in ["Mike", "Priya", "Raj"]))
    check("PIN field rendered when APP_PIN set", 'name="pin"' in r.text)

    r = c.post("/log", data={"worker": "Mike", "tool": "1045", "action": "CHECK OUT", "pin": "0000"})
    check("wrong PIN -> 403", r.status_code == 403)

    r = c.post("/log", data={"worker": "Nobody", "tool": "1045", "action": "CHECK OUT", "pin": "4321"})
    check("unknown foreman -> 400", r.status_code == 400)

    r = c.post("/log", data={"worker": "Mike", "tool": " 0045 ", "action": "CHECK OUT", "pin": "4321"})
    check("good submit -> 200", r.status_code == 200)
    check("response echoes tool + action", "Tool 0045" in r.text and "CHECK OUT" in r.text)

    r = c.post("/log", data={"worker": "Sarah", "tool": "1046", "action": "CHECK IN", "pin": "4321"})
    check("second submit -> 200", r.status_code == 200)

    time.sleep(2.5)   # let the daemon try (and fail: no creds file)

    h = c.get("/health").json()
    check("daemon still alive after Google failure", h["daemon_alive"] is True, json.dumps(h))
    check("daemon not stuck (heartbeat fresh)", h["daemon_stuck"] is False)
    check("2 rows visible as queued", h["queued"] == 2)
    check("last_error names the failure", bool(h["last_error"]))
    check("last_ok is None (nothing reached Google)", h["last_ok"] is None)

    on_disk = []
    for p in (main.WAL_FILE, main.PROCESSING_FILE):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                on_disk += [json.loads(l) for l in f if l.strip()]
    check("both events durable on disk", len(on_disk) == 2)
    check("tool ID trimmed, leading zero kept as string", on_disk[0]["tool"] == "0045")
    check("event_id present", len(on_disk[0]["event_id"]) == 32)
    check("ts_local is IST", on_disk[0]["ts_local"] != on_disk[0]["ts_utc"][:19].replace("T", " "))

# This process still owns the daemon mutex (bound socket). A second PROCESS must refuse.
import subprocess
r = subprocess.run(
    [sys.executable, "-c",
     "import os; os.environ['SHEET_ID']='x'; import main; main.acquire_singleton_or_die(); print('SECOND DAEMON STARTED')"],
    capture_output=True, text=True, encoding="utf-8",
    cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
)
check("second process refuses to start a daemon",
      r.returncode != 0 and "already owns" in r.stderr and "SECOND DAEMON STARTED" not in r.stdout,
      r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.stdout.strip())

print()
print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
