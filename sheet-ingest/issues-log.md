# Issues Log

Where this skill's advice turned out wrong, or a rule failed in the field.

**Why this file exists.** Same pattern as `shape-first/issues-log.md` and
`system-design/issues-log.md`: corrections normally overwrite the reasoning that
produced them. This keeps both, so a hard-won rule is not casually overruled.

**How to use it.** When a rule here fails — a harness that passed while rows were
lost, a threshold that cried stuck during a legitimate retry, a Sheet-side
behaviour that differs from what `write-path.md` claims — append an entry
**and** fix the reference file in the same pass.

---

## Open — not yet verified

| Claim in the skill | Status | How to close |
|---|---|---|
| `append_rows(..., value_input_option="RAW")` against a **live** Sheet keeps `0045` as text and lands 6 columns in A–F | **unverified** — no service account on the build machine | Deployment day: one row, then look at the grid |
| The service-account scopes gspread requests are sufficient for `open_by_key` + `append_rows` on a Sheet shared as Editor | unverified | same |
| Phone rendering: `prompt()` for the PIN, `inputmode="numeric"`, 96 px buttons, `localStorage` under a real mobile browser | unverified — template checked via TestClient only | one real phone |
| `DAEMON_STALE_AFTER = 120` never flags a legitimate 7-attempt ladder as stuck | derived from the formula, not observed under a real outage | watch `/health` through the first real 429 or outage |

## How this skill was tested, and what the test said about it

**2026-09-02 — control run (no skill). The honest result: it did not need the
skill.** A fresh general-purpose agent, told to use its own knowledge only, was
given a different scenario in the same family: three biometric devices POST
punches, Google Sheet is the only store, 200 punches in 2 minutes at 9:00 AM,
owner's requirement "kill -9 mid-write, restart, every accepted punch lands
exactly once". It was also asked, explicitly, to label each test EXECUTED or
DESCRIBED.

It produced, unprompted: fsync-before-200 with the durability contract stated in
a comment; the same lock held by the request path and the flusher; `flock`
singleton with a stated reason (two flushers double-write); `gc.set_timeout(30)`
with the reason (a hung socket must not freeze the flusher); `RAW` with the
reason (`"007"`); `def` not `async def`; a fully-guarded flusher loop with
exponential backoff; `RESTART=always` in systemd; and a test plan where every
test carried a real command and three assertions. Roughly 15 of 17 checklist
items, and it opened by saying plainly that nothing had been run.

**It beat this skill in four places**, all now folded in:

1. **Read-back exactly-once.** `known = set(sheet.col_values(1)[1:])`, append
   only `journal − known`, re-read after any failed or ambiguous call, settle
   3 s first because an append from the previous life may still be landing. It
   named the residual window itself. → `write-path.md` §8b.
2. **Content-hash keys.** `sha1(employee|device|punched_at)` so a device
   retrying blind collapses to one row — a uuid minted at accept cannot do
   this. → `write-path.md` §8a.
3. **Subprocess chaos harness.** Real `SIGKILL` at random instants, 30
   iterations, and a fault-injecting fake (kill-after-apply, delayed-apply,
   down-until, fail-after-apply). Crucially it asserted that the duplicate
   detector **must fire** when delayed-apply exceeds the settle delay — a
   detector that has never fired is not known to work. → `proving-it.md` rule 4.
4. **Week-one failures.** Clock skew on a no-NTP box → JWT `invalid_grant` →
   every flush fails silently; a human sorting the tab moves the key column;
   devices that do not retry. → `failure-catalogue.md` #19–23.

It missed two things this skill has: a **progress heartbeat** (its `/health`
returns `synced` and `pending`; a blocked-in-socket flusher with a stale
`pending` reads the same as a healthy idle one — it pushed the stuck alarm to an
external cron), and it **cuts torn tails** rather than quarantining them
(defensible: a torn line was never acked; but the bytes are gone).

**What this means for the skill — do not overclaim it.** The blueprint that lost
14 of 20 rows and the control run that got it right differ mainly in the brief.
The control was handed the crash oracle and the executed/described question up
front. So this skill's leverage is **not** teaching a well-briefed agent the
write path; it is:

- the three questions at the top of `SKILL.md`, which is what a vague brief
  lacks;
- the measured numbers, so nobody re-derives 14/20 by losing rows;
- `failure-catalogue.md` for reviewing a design that **arrives already written** —
  which is the actual job here, and the one the control was never asked to do;
- the passing template, so a weekend is not spent rebuilding a harness.

If a future run shows a well-briefed agent also produces the harness rules
unprompted, cut this skill down to the three questions and the catalogue. That
would be the correct outcome, not a failure.

**2026-09-02 — GREEN run (with skill), same punch scenario. The skill works as a
ratchet, not as a teacher.**

It read `SKILL.md`, all three reference files, the issues-log and the template,
then produced a design that is strictly better than both earlier runs:

- **Kept the skill's write path verbatim** where the skill was right —
  fsync-then-200, rename-under-lock, torn-line quarantine, 30 s timeout,
  progress heartbeat, port mutex, RAW, `def` route, whole-tick guard. It kept
  the heartbeat and the quarantine, which is exactly what the control missed.
- **Adopted the control's read-back design** — because it was in `write-path.md`
  §8b by then. This is the point of the skill: a win discovered once in a
  control run reached the next build without anyone remembering it.
- **Deviated in four places, each with a reason stated up front**: natural key
  instead of uuid (a device retrying blind), read-back instead of `UNIQUE()`
  (the owner's requirement is on the tab, not a pivot), tick-loop retry that
  re-reads first instead of tenacity (a blind retry after a timeout is exactly
  the duplicate Case B accepts), JSON body instead of `Form()` (no
  `python-multipart`, and the boot test still runs). All four are correct for
  its scenario.

**Three things it added that neither earlier run had**, now folded into
`proving-it.md` and `failure-catalogue.md`:

1. **A positive control for the harness itself** — `tests/naive_main.py`, the
   blueprint shape, which the chaos harness must FAIL (`dupes >= 1` and
   `lost >= 1`). This is [[exit-zero-is-not-proof]] applied one level up: I had
   the rule for greps, not for the harness.
2. **INCONCLUSIVE as a failure state** — kills placed deliberately at K1 (before
   Google) and K2 (Google has it, delete pending), with an assertion that both
   fired. A chaos run whose kills all landed in idle time is a green that means
   nothing.
3. **Call-count assertions** — after a write-then-timeout, `col_values` called
   exactly twice and `append_rows` zero more times. Outcome-only assertions pass
   a design that was merely lucky.

It also caught a compounding failure nothing else had: at ~150k rows the startup
`col_values` read starts brushing the 30 s timeout, `_known` can never load, and
an app that ran for a year stalls permanently (#24), plus `.sheet1` silently
meaning "leftmost tab" (#25).

**Verdict on the skill.** RED (blueprint, no skill, vague brief): lost 14/20,
did not boot. CONTROL (no skill, sharp brief): correct write path, ~15/17, four
things better than the skill. GREEN (skill + sharp brief): everything the
control had, plus what the control missed, plus three harness rules and two
failure modes neither had. So the skill's measured value is **accumulation** —
it carried the control's discoveries forward — not instruction. Keep the three
questions at the top, keep the catalogue, and keep folding each run's wins back
in. That is the whole mechanism.

## Closed — corrections made during the build

**2026-09-02 — the first fix lost the torn line.** `proving-it.md` rule 4 said
"stop at the bad line, keep it". The implementation `break`-ed on it, sent the
good batch, then `os.remove`-d the file it was in. Case C of `crash_test.py`,
asserting the torn text is readable afterwards, caught it. Rule now: a "keep
it" claim needs a test that reads the kept thing back. `write-path.md` §9.

**2026-09-02 — the harness was a mirror.** `wal_repro.py` and `crash_test.py`
carried a hand-copied `daemon_loop_fixed` that matched `main.py` that day. The
veteran pass refused sign-off: same shape as `cf_deploy.py` building its publish
folder from the previous publisher's staging output — a second instrument built
on the first one's output is not independent. Rewritten to `importlib`-load the
shipped file. The original file loaded the same way reproduced 6/20 landed,
14 lost exactly, confirming the copy had not drifted *yet*. `proving-it.md`
rule 1.

**2026-09-02 — no request timeout, health said alive.** The veteran bet on it as
the week-one field failure: a half-open cell connection blocks the daemon
forever and `/health` reports `daemon_alive: true`. Closed with
`gc.set_timeout(30)` (traced to gspread 6.2.1 `http_client.py:122`) plus a
progress heartbeat; Case D proves the pair. `write-path.md` §4–5.

**2026-09-02 — smoke-test rows at the repo root.** Two fake rows in
`wal.jsonl.processing` at the root, gitignored, would have shipped to the real
Sheet on first deploy. All harnesses now write under `tests/run_*/`.
`proving-it.md` rule 9.

## Watch first — the re-priced guesses

1. **1.5 s fake latency** is a guess at site cell data. If real round trips are
   5 s, the batching window and the stuck threshold are both still fine, but
   re-run `wal_repro.py fixed` with `SHEETS_LATENCY = 5` once to be sure.
2. **500 rows per call** is below the documented Sheets request limits but was
   chosen by feel. If a real backlog ever hits it, check the response size.
3. **Office scale only.** The single-process, single-lock design is the whole
   reason this is simple. If a second box or a second process is ever needed,
   this skill's answer is "no — put a database in front", not "add a
   distributed lock".
