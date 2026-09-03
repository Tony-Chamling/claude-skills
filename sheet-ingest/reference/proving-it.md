# Proving It

Read this before writing a single test for an ingest app, and again when a test
passes and you are about to say "done".

The premise: the first design of this app came with a Phase-4 test section —
three tests, each described step by step, each ending in success. None had been
run. When run, the app did not boot, the batching test lost 14 of 20 rows, and
the crash-recovery reasoning was backwards. **A described test is a prediction.
It has the same evidential weight as the design it describes.**

---

## Harness architecture

```
tests/
  wal_repro.py        shift-start concurrency: submitted vs landed vs lost
  crash_test.py       seeded crash states + hang, against the real daemon functions
  smoke_test.py       TestClient end-to-end with NO credentials, + cross-process guard
  blueprint_main.py   the original buggy file, frozen: the regression baseline
  run_*/              every file a harness writes; gitignored
```

All three harnesses share one shape:

```python
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

main = load("crib_main", os.path.join(HERE, "..", "main.py"))   # the SHIPPED file
main.WAL_FILE = os.path.join(RUN_DIR, "wal.jsonl")               # redirect its paths
main.PROCESSING_FILE = ...
main.QUARANTINE_FILE = ...
main.FLUSH_INTERVAL = 0.5
main.worksheet = lambda: FakeSheet()                              # the ONLY substitution
```

Module-level constants are read at call time by the functions that use them, so
reassigning `main.WAL_FILE` after import redirects the real code. `worksheet` is
looked up as a global inside the retried function, so the fake is what
`append_rows` is called on — through the real tenacity decorator.

## The nine rules, each with the incident that made it a rule

**1. Import the real file. Never re-implement the daemon in the harness.**
The first harness carried a hand-copied `daemon_loop_fixed`. It matched
`main.py` line for line that day and proved the fix. The veteran refused
sign-off: a copy passes forever while the shipped file drifts. Rewritten to
`importlib`-load `main.py` and drive it through `TestClient`; the original file
loaded the same way reproduced the identical 6/20 landed, 14 lost — which is how
you know the earlier copy had not drifted *yet*.

**2. Fake only the boundary.** `worksheet()` returns an object with
`append_rows(rows, value_input_option=None)` that sleeps, then appends to
`sheet.jsonl`. Nothing inside the app is stubbed: lock, rotate, quarantine,
retry, heartbeat, health all run for real.

**3. Faster ticks are a harder test.** The blueprint sleeps 2 s / 5 s; the
harness scales its `time` module by 10 (`bp.time = FastTime()`). The shipped
file runs at `FLUSH_INTERVAL = 0.5`. More rotations per second means more
chances for a route append to collide with a daemon rotate. If it passes at
0.5 s it passes at 5 s. The reverse is not true.

**4. A crash is the files it leaves behind.** You cannot `kill -9` a thread
inside a test. You can write the exact on-disk state each crash point produces
and then call `_drain_once()` as a restart would:

| Case | Seed | Expect |
|---|---|---|
| A — killed after rotate, before Google | rows in `wal.jsonl.processing`, empty sheet | 2 landed, processing gone: exactly once |
| B — killed after Google accepted, before delete | rows in `.processing` **and** already in the sheet | 4 landed, 2 distinct `event_id`: at-least-once, dedupable |
| C — power cut mid-append | `wal.jsonl` with one good line and one cut mid-string | 1 landed, torn line in `wal.quarantine`, processing gone |

Case C found a bug in the first fix (see `write-path.md` §9). The seed for C is
literally `f.write('{"event_id": "cccc", "worker": "Da')` — no newline, no close.

**Rule 4, the stronger form (Linux, from the control run in `issues-log.md`):**
run the service as a subprocess; a `chaos.py` starts it, starts the load, sends
`SIGKILL` at K random instants in the burst window, restarts within 0.2 s, waits
for `/health` to show `pending == 0`, then asserts. Thirty iterations. The fake
Sheet grows knobs so the crash can be placed at the worst instants:

| Knob | What it simulates | What must hold |
|---|---|---|
| kill after apply | Google took the batch; the process died before it knew | no duplicates |
| delayed apply, < settle | the batch lands during the restart's settle wait | no duplicates |
| delayed apply, > settle | the residual window | duplicates **must** fire — proves the detector works |
| down until T | an outage during the burst | every POST still 200 in < 300 ms; `pending` climbs, then drains |
| fail after apply | applied, response lost | no duplicates after resync |

Three assertions, every iteration, against an independent read of the key
column:

```python
assert len(sheet) == len(set(sheet)),  "DUPLICATES"
assert acked <= set(sheet),            "LOST after its 200"
assert set(sheet) <= sent,             "PHANTOM rows"
```

Seeding (the table above this) is the Windows-friendly, thread-level form and
found real bugs. The subprocess form is the one to run before a Linux deploy.

**Three assertions that make a chaos harness trustworthy** (from the GREEN run,
`issues-log.md`). Without these it reports green for the wrong reasons:

1. **A positive control for the harness itself.** Keep `tests/naive_main.py` —
   the shipped app with `_known = set()` never re-read and truncate-after-send
   instead of rename, i.e. the blueprint shape. Run the same harness against it
   and require at least one run to report `dupes >= 1` and at least one to
   report `lost >= 1`. If it reports 0/0, the harness has stopped measuring;
   fix the harness before believing anything it says about the real app.
2. **The dangerous window must be proven hit.** Place kills deliberately, not
   only randomly: K1 the first moment `.processing` exists and the fake's append
   log has not grown (before Google), K2 the first moment the log grew while
   `.processing` still exists (Google has it, delete pending). Assert both fired
   in the run. If they did not, print INCONCLUSIVE and **count it as a
   failure** — a kill test whose kills all landed in idle time is a pass that
   means nothing.
3. **Count the calls, not just the rows.** After a write-then-`ReadTimeout`, the
   assertion is `col_values` was called exactly twice and `append_rows` zero
   more times — not merely that the row count came out right. Outcome-only
   assertions pass a design that was lucky; call-count assertions fail a blind
   retry even when the blind retry happened to produce the right answer.

The fake needs matching knobs: raise before writing (dead link), write then
raise (applied, response lost), and sleep on both sides of the write so a kill
can land in either half.

**5. A hang is an Event that never sets.**

```python
class HangingSheet:
    def append_rows(self, rows, value_input_option=None):
        release.wait()
main.worksheet = lambda: HangingSheet()
main.DAEMON_STALE_AFTER = 1.0      # 120 in production; scaled so the test takes 3 s
```

Start the real `daemon_loop` in a thread, wait 2.5 s, call the real
`health_check()`. Expect `daemon_alive: True` **and** `daemon_stuck: True`. The
first alone is the bug; the pair is the proof.

**6. Prove a guard can say NO with a real second process.** Calling
`acquire_singleton_or_die()` twice in one process proves the bind conflicts. It
does not prove `--workers 2` is refused. `subprocess.run([sys.executable, "-c",
"import main; main.acquire_singleton_or_die()"])` while the parent still holds
the socket, assert non-zero exit and the refusal string in stderr. Pass
`encoding="utf-8"` — see `python-subprocess-cp1252`.

**7. Boot from the exact requirements.txt in an empty venv.** `python -m venv`,
`pip install -r requirements.txt`, `python -c "import main"`. The blueprint
died here with `RuntimeError: Form data requires "python-multipart"`. Then
`-W error::DeprecationWarning` on the same import to surface `on_event` and
`utcnow`.

**8. Zero matches is not absence.** After moving the harness into `tests/`, the
paths were rewritten with `sed`. `grep` for the old strings returned nothing —
which is also what a broken grep returns. The positive control: grep for the
**new** string and require the expected count. Both, every time.

**9. Test rows never touch the repo root — and that includes the dev server.**
The smoke test once left `wal.jsonl.processing` at the root with two fake rows.
Gitignored, invisible, and the daemon would have shipped them to the real Sheet
on first deploy. Every harness redirects `main.WAL_FILE` under
`tests/run_<name>/`.

**It came back a day later through a different door** (2026-09-03): a dev
launcher started the real app from the repo directory to check a UI change, and
four browser-typed rows landed in the root WAL. The harnesses were clean; the
launcher was not. Anything that starts the real app — a launch config, a
`run.ps1`, a manual `python main.py` while poking at the UI — must redirect the
WAL too. The rule is not "harnesses write elsewhere", it is **"only the deployed
instance may ever write to the real WAL path"**. Check with `ls wal.*` at the
root after any UI session.

## Reading the numbers

`wal_repro.py` prints five lines. Only one matters:

```
Foreman submits:    20   (every one returned 200 OK)
Rows in the Sheet:  20
Still queued:        0
DUPLICATES:          0
LOST FOREVER:        0   <- the only number that can fail the design
```

- `LOST` = submitted − landed − still queued. Queued is not lost; it lands next
  tick.
- `DUPLICATES > 0` is acceptable and expected after Case-B crashes; it is a
  dedup job for the Sheet.
- The blueprint baseline prints `LOST FOREVER: 14`. Keep `blueprint_main.py`
  frozen so that line never changes. If it ever prints 0, the harness has
  stopped measuring — that is the failure to investigate, not a success.

Compare on `worker|tool|action`, not on timestamps: the server mints the
timestamp and id, the harness does not know them.

## What the harnesses cannot reach

Say this in the HANDOFF, every time:

- The real `append_rows` call against a real Sheet: scopes, sharing, quota, what
  `RAW` looks like in the live grid.
- Phone rendering: viewport, keyboard type, `prompt()`, button size in a real
  hand.

Both are deployment-day checks with a real service account and a real phone.
They are not blockers for sign-off; they are the honest edge of a sandboxed
proof.

## The sequence that worked

1. Boot test in a venv (rule 7). Nothing else matters if it does not start.
2. `wal_repro.py blueprint` — measure the loss. Get the number before fixing.
3. Fix. `wal_repro.py fixed` — 0 lost.
4. `crash_test.py` — A, B, C. C found a bug in the fix.
5. Veteran pass. It found the timeout gap and the mirror harness.
6. Timeout + heartbeat; Case D; harness rewritten to import (rules 1, 5).
7. `smoke_test.py` with the cross-process guard (rule 6).
8. Veteran re-check against disk. Sign-off.

Findings from 4–5 go back to 3, never to 1. A fix is done when the harness that
found the bug runs clean **and** nothing else regressed.
