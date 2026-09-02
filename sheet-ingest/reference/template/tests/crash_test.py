"""
Crash and hang cases against the SHIPPED daemon: imports main.py and
calls its real _drain_once / daemon_loop / health_check. Only Google is faked.

  A. killed AFTER wal->processing rotate, BEFORE Google accepted   -> lands exactly once
  B. killed AFTER Google accepted, BEFORE processing file deleted   -> lands twice (at-least-once, same event_id)
  C. power cut mid-append leaves a torn line                        -> good row lands, torn line quarantined
  D. Google accepts the socket and never answers                    -> /health says stuck, not green

Run from the repo root: python tests/crash_test.py
"""

import importlib.util
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "run_crash")
os.makedirs(RUN_DIR, exist_ok=True)
os.environ["SHEET_ID"] = "harness"

SHEET_FILE = os.path.join(RUN_DIR, "sheet.jsonl")
WAL_FILE = os.path.join(RUN_DIR, "wal.jsonl")
PROCESSING_FILE = WAL_FILE + ".processing"
QUARANTINE_FILE = os.path.join(RUN_DIR, "wal.quarantine")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


main = load("crib_main", os.path.join(HERE, "..", "main.py"))
main.WAL_FILE = WAL_FILE
main.PROCESSING_FILE = PROCESSING_FILE
main.QUARANTINE_FILE = QUARANTINE_FILE


class FakeSheet:
    def append_rows(self, rows, value_input_option=None):
        time.sleep(0.2)
        with open(SHEET_FILE, "a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")


main.worksheet = lambda: FakeSheet()

rows = [
    {"event_id": "a" * 32, "ts_utc": "2026-09-03T00:30:01+00:00", "ts_local": "2026-09-03 06:00:01",
     "worker": "Mike", "tool": "1045", "action": "CHECK OUT"},
    {"event_id": "b" * 32, "ts_utc": "2026-09-03T00:30:02+00:00", "ts_local": "2026-09-03 06:00:02",
     "worker": "Sarah", "tool": "1046", "action": "CHECK OUT"},
]


def fresh():
    for p in (WAL_FILE, PROCESSING_FILE, QUARANTINE_FILE, SHEET_FILE):
        if os.path.exists(p):
            os.remove(p)


def seed(path, events):
    with open(path, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


results = []


def verdict(name, ok, detail):
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name)
    print("      " + detail)
    print()


# --- A: killed before Google got it ------------------------------------------
fresh()
seed(PROCESSING_FILE, rows)            # what the disk looks like after kill -9 mid-flight
main._drain_once()                      # the "restart"
landed = read_jsonl(SHEET_FILE)
verdict("A  killed before Google accepted -> restart -> exactly once",
        len(landed) == 2 and not os.path.exists(PROCESSING_FILE),
        f"landed={len(landed)} processing_gone={not os.path.exists(PROCESSING_FILE)}")

# --- B: killed after Google got it, before the delete ------------------------
fresh()
seed(PROCESSING_FILE, rows)
FakeSheet().append_rows([[r["event_id"], r["ts_utc"], r["ts_local"], r["worker"], r["tool"], r["action"]] for r in rows])
main._drain_once()
landed = read_jsonl(SHEET_FILE)
ids = [r[0] for r in landed]
verdict("B  killed after Google accepted, before WAL cleared -> at-least-once",
        len(landed) == 4 and len(set(ids)) == 2,
        f"landed={len(landed)} distinct event_ids={len(set(ids))}  (=UNIQUE() on the Sheet collapses them)")

# --- C: torn last line --------------------------------------------------------
fresh()
with open(WAL_FILE, "w", encoding="utf-8") as f:
    f.write(json.dumps(rows[0]) + "\n")
    f.write('{"event_id": "cccc", "ts_utc": "2026-09-03T00:30:03+00:00", "worker": "Da')   # power cut here
main._drain_once()
landed = read_jsonl(SHEET_FILE)
q = open(QUARANTINE_FILE, encoding="utf-8").read() if os.path.exists(QUARANTINE_FILE) else ""
verdict("C  power cut mid-append leaves a torn line -> good row lands, torn line kept",
        len(landed) == 1 and '"worker": "Da' in q and not os.path.exists(PROCESSING_FILE),
        f"landed={len(landed)} torn_line_in_quarantine={'Da' in q} processing_gone={not os.path.exists(PROCESSING_FILE)}")

# --- D: Google accepts the connection and never answers ------------------------
fresh()
release = threading.Event()


class HangingSheet:
    def append_rows(self, rows, value_input_option=None):
        release.wait()                  # a half-open socket with no timeout looks exactly like this


main.worksheet = lambda: HangingSheet()
main.FLUSH_INTERVAL = 0.2
main.DAEMON_STALE_AFTER = 1.0           # production: 120 s; scaled so the test takes 3 s not 3 min
seed(WAL_FILE, rows[:1])
main.beat()
t = threading.Thread(target=main.daemon_loop, daemon=True)
main._daemon_thread = t
t.start()
time.sleep(2.5)
h = main.health_check()
verdict("D  Google hangs -> /health reports stuck (thread is alive, but not progressing)",
        h["daemon_alive"] is True and h["daemon_stuck"] is True and h["queued"] == 1,
        json.dumps(h))
release.set()

print(f"{sum(results)}/{len(results)} cases passed")
sys.exit(0 if all(results) else 1)
