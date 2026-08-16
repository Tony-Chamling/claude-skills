# Failure Atlas

Every failure here actually happened on this machine, to this user's own work,
and was measured rather than imagined. That is why this file exists instead of a
generic bug taxonomy: these are the shapes that get past him specifically.

Read it when deciding what to attack. Each class ends with **the test** — the
concrete thing to try.

---

## The pattern across all of them

**The dangerous failures here are silent.** They report success while doing
nothing, or produce a confident wrong answer. Loud crashes are rare and cheap.

So the highest-yield question in any test of this user's work is not "does it
work?" but:

> **"If this were broken, would anything have told me?"**

If the answer is no, you have found the real defect, whether or not it is
currently broken.

---

## Class A — The check that cannot fail

The worst class, and the most common. A test, search or task reports success
without having verified anything. Six measured instances:

| Instance | What it did |
|---|---|
| `Select-String -SimpleMatch` with `\|`, `.` or `*` in the pattern | Searches the metacharacters **literally** → 0 matches, and exits True. A failed search reads as a clean pass. Cost a false "the banner is missing" claim, 2026-08-16 |
| Test asserting a hardcoded number | Passed green while the fact underneath it had changed. Happened **three times in one day** |
| Test harness with no assertion floor | Reported `All 2 passed`, exit 0, over code that did not exist |
| `schtasks` scheduled task | Reported `Last Result 0` while doing nothing — battery policy blocked it; bare `python` hit the Store stub |
| `subprocess.run(text=True)` on Windows | Returned `stdout=None` on a single emoji (cp1252 decode), and the caller read that as empty output |
| `git commit -m "…"` with a `"` in the message | Failed with "pathspec did not match"; the commit simply was not there |

**The generalisation:** a green result is a *claim*, and claims are oracles you
must check, not conclusions you may rest on.

**The test:**
1. Break it on purpose. Feed bad input, delete the file, invert the assertion.
   If the check still passes, the check is decorative — report it as a defect in
   its own right, at High or above.
2. Assert the **shape**, not the figure. `count > 180` survives; `count == 198`
   is a future false failure or a false pass.
3. For anything reporting an exit code, verify the *effect* separately — read the
   file back, count the rows, check the timestamp.

---

## Class B — The measurement corrupts its own baseline

The test writes into the thing it is measuring, so the number is fiction.

- An acceptance script ran a component against the **live** index and wrote its
  own test runs into the very log being used as evidence for that component's
  performance.
- A benchmark measured "26ms" immediately after a full warm walk of the same
  tree. Cold, the same operation took 1.5s → 3.6s and broke a timing test.
- A scorer was probed using the transcript it was itself writing, so the needles
  matched their own creation. It scored **100%**.

**The generalisation:** if the experiment can reach live state, it is not an
experiment. This is now a standing rule on this machine.

**The test:**
- Copy to a sandbox. Point the thing at sandbox paths. Confirm the live artefacts
  have not been touched (mtime check before and after).
- Cold-run every benchmark, or report no number at all.
- Never validate a detector using data the detector just produced.

---

## Class C — The wrong oracle question

A router was hand-scored **9/10** asking *"is this record plausibly related?"*
The real oracle asked *"did the user actually open it?"* — and scored **4%**.

Same component, same data, **25× gap**, purely from the question.

**The generalisation:** the metric is only as good as the question, and a
flattering question produces a flattering number that survives review because
nobody re-reads the question.

**The test:** for any quality claim, ask *what exactly was measured, and would a
useless version of this score well on that measure?* If yes, the metric is broken
before the product is.

---

## Class D — Identity and assumption errors

Things that are "obviously" unique or comparable, and are not.

- **A filename is not an identifier.** Every skill here is `SKILL.md`, every app
  has a `HANDOFF.md`. Basename matching scored two unrelated things as the same.
- **One path has four spellings.** PowerShell writes `\`, Git Bash writes `/`,
  and JSON-escaping doubles the separators. Compare normalised or not at all.
- `Split-Path -Parent` on a **non-existent** path returns its container — which
  for a profile path is the profile root. The walk descended into AppData and
  never returned.
- `@($missingProperty)` is `@($null)` with Count **1**, not 0.
- `Sort-Object When` / `Group-Object` **cannot read a hashtable key** in
  PowerShell 5.1. It silently reverses the list. No error is raised.

**The test:** feed it two different things that share a name; feed it the same
path in three spellings; feed it a missing property, an empty collection, and a
path that does not exist. Check it distinguishes them.

---

## Class E — The environment lies

- `~\Downloads` **exists but is empty** — the real downloads folder is
  `D:\Download`. Hardcoded paths fail silently against a valid empty directory.
- Quick Heal deletes `git.exe` when git **runs**, not when it is scanned.
- Skills live in two per-account caches; `~/.claude/skills` is not the whole
  picture.
- A Google Apps Script web app **hangs on load** — no error — when new code adds
  an OAuth scope until it is re-authorised.

**The test:** never trust a path because it exists. Confirm it contains what you
expect. Run on the real machine, not an assumed one. For anything scheduled or
deployed, confirm it ran *and did work*, separately.

---

## Class F — The fix nobody verified against the real target

- **RapidOCR v6** produced visibly better raw OCR text and **worse** extracted
  field scores. Reverted. Judging on raw output would have shipped a regression.
- A **Gemini fallback** silently overwrote correct invoice totals with its own
  guesses. Constrained to blanks-only, grounded in the OCR text.
- **markitdown** corrupted long digit strings — bank account numbers — invisible
  unless you checked that specific field.

**The generalisation:** improvement on a proxy is not improvement. Score against
the verified answer, on the field that matters.

**The test:** ask what the change was *supposed* to improve, then measure that
directly against a known-correct baseline. If no such baseline exists, the honest
finding is "this change is unverifiable as built" — which is itself worth
reporting.

---

## Adding to this atlas

Add a class when a bug reaches the user that this skill should have caught. Write
what **generalises**, not the anecdote — a class earns its place by catching the
next one, not by recording the last one.

Record false positives too. A finding you reported that turned out to be wrong
costs trust faster than a miss costs bugs, and the correction belongs here where
the next run will read it.
