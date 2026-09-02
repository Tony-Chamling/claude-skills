"""
Shift-start harness for the Tool Crib Tracker. Runs the REAL code, not a copy.

  python wal_repro.py blueprint   -> imports tests/blueprint_main.py (the original, verbatim)
  python wal_repro.py fixed       -> imports main.py (the shipped file)

Either way: the real FastAPI app is started under TestClient (real lifespan, real
daemon thread, real POST /log route). The only substitution is Google itself —
append_rows is a fake that sleeps for one realistic round trip, then records what
"landed in the Sheet". Then 5 foremen submit 20 checkouts over ~2 seconds and we
compare submitted vs landed.

Run from the repo root: python tests/wal_repro.py <mode>
"""

import importlib.util
import json
import os
import sys
import threading
import time

MODE = sys.argv[1] if len(sys.argv) > 1 else "blueprint"
HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "run_" + MODE)
os.makedirs(RUN_DIR, exist_ok=True)

SHEET_FILE = os.path.join(RUN_DIR, "sheet.jsonl")
SUBMITTED_FILE = os.path.join(RUN_DIR, "submitted.jsonl")
WAL_FILE = os.path.join(RUN_DIR, "wal.jsonl")
PROCESSING_FILE = WAL_FILE + ".processing"
QUARANTINE_FILE = os.path.join(RUN_DIR, "wal.quarantine")

for p in (WAL_FILE, PROCESSING_FILE, QUARANTINE_FILE, SHEET_FILE, SUBMITTED_FILE):
    if os.path.exists(p):
        os.remove(p)

# One gspread append_rows round trip. 1.5 s is the HAPPY PATH on site cell data,
# not a 429 backoff. The blueprint's own retry ladder can hold this window open
# for two minutes.
SHEETS_LATENCY = 1.5

os.environ["SHEET_ID"] = "harness"
os.environ["FOREMEN"] = "Mike,Sarah,Dave,Priya,Raj"
os.environ.pop("APP_PIN", None)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeSheet:
    """Stands in for gspread's Worksheet. Slow, then durable."""

    def append_rows(self, rows, value_input_option=None):
        time.sleep(SHEETS_LATENCY)
        with open(SHEET_FILE, "a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")


fake = FakeSheet()

if MODE == "blueprint":
    app_mod = load("bp_main", os.path.join(HERE, "blueprint_main.py"))
    app_mod.WAL_FILE = WAL_FILE
    app_mod.batch_write_to_sheets = lambda rows: fake.append_rows(rows)

    class FastTime:
        """The blueprint sleeps 2 s / 5 s between ticks. Scale by 10 so the run is short;
        faster ticks mean MORE contested reads, never fewer."""
        sleep = staticmethod(lambda s: time.sleep(s / 10))

    app_mod.time = FastTime()
else:
    app_mod = load("crib_main", os.path.join(HERE, "..", "main.py"))
    app_mod.WAL_FILE = WAL_FILE
    app_mod.PROCESSING_FILE = PROCESSING_FILE
    app_mod.QUARANTINE_FILE = QUARANTINE_FILE
    app_mod.FLUSH_INTERVAL = 0.5
    app_mod.worksheet = lambda: fake

from fastapi.testclient import TestClient  # noqa: E402

FOREMEN = ["Mike", "Sarah", "Dave", "Priya", "Raj"]


def key(worker, tool, action):
    return worker + "|" + tool + "|" + action


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def drained():
    wal_empty = (not os.path.exists(WAL_FILE)) or os.path.getsize(WAL_FILE) == 0
    return wal_empty and not os.path.exists(PROCESSING_FILE)


with TestClient(app_mod.app) as c:
    # 5 foremen, each grabbing 4 tools, over about 2 seconds of the 6 AM rush.
    for round_no in range(4):
        for i, name in enumerate(FOREMEN):
            tool = str(1040 + round_no * 10 + i)
            r = c.post("/log", data={"worker": name, "tool": tool, "action": "CHECK OUT"})
            assert r.status_code == 200, (r.status_code, r.text[:200])
            with open(SUBMITTED_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps({"worker": name, "tool": tool, "action": "CHECK OUT"}) + "\n")
            time.sleep(0.1)

    # Wait for the daemon to go quiet: nothing queued, twice in a row, max 20 s.
    quiet, deadline = 0, time.time() + 20
    while time.time() < deadline and quiet < 2:
        time.sleep(0.4)
        quiet = quiet + 1 if drained() else 0
    time.sleep(SHEETS_LATENCY + 0.5)   # one more round trip in case a batch is mid-flight

submitted = [key(e["worker"], e["tool"], e["action"]) for e in read_jsonl(SUBMITTED_FILE)]
landed = [key(r[-3], r[-2], r[-1]) for r in read_jsonl(SHEET_FILE)]       # both layouts end worker,tool,action
queued = [key(e["worker"], e["tool"], e["action"]) for e in read_jsonl(WAL_FILE) + read_jsonl(PROCESSING_FILE)]

lost = [k for k in submitted if k not in landed and k not in queued]
dupes = len(landed) - len(set(landed))

print()
print("MODE:              ", MODE, "  (real app under TestClient, only Google faked)")
print("Foreman submits:   ", len(submitted), "(every one returned 200 OK)")
print("Rows in the Sheet: ", len(landed))
print("Still queued:      ", len(queued))
print("DUPLICATES:        ", dupes)
print("LOST FOREVER:      ", len(lost))
if lost:
    print()
    print("  Gone (foreman saw a green 'Logged!', the row does not exist):")
    for k in lost[:8]:
        w, t, a = k.split("|")
        print("   ", w, "->", t, a)
    if len(lost) > 8:
        print("    ... and", len(lost) - 8, "more")
print()
