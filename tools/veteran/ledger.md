# The Ledger

Everything here happened on this machine, to Tony's own work, and was **measured
rather than remembered**. Filed by **shape**, never by app — the value is
recognising the mechanism in a project that does not exist yet.

**Grep this file. Do not read it whole.** Each instance is one line carrying its
date, domain and keywords. The class heading above it carries the generalisation
and the test.

Instance format: `- DATE **domain** — what happened -> what it cost`

Growth rule: **prefer a new instance line to a new class.** A class earns its
place by catching the *next* one, not by recording the last. Warn past 400 lines.

---

## The pattern across all failure classes

The dangerous failures here are **silent**. They report success while doing
nothing, or return a confident wrong answer. Loud crashes are rare and cheap.

> **The highest-yield question: "If this were broken, would anything have told me?"**

If the answer is no, that is the defect — whether or not it is broken today.

---

# Failure classes

## F-A — The check that cannot fail

**Shape:** a green result that verified nothing. Success is *reported by the thing
being tested* instead of *observed independently*.
**Test:** break it on purpose — feed bad input, delete the file, invert the
assertion. If it still passes, the check is decorative: report that as a defect in
its own right, High or above.

- 2026-08-16 **powershell** — `Select-String -SimpleMatch` with a pipe in the pattern searches metacharacters literally -> 0 matches, **exits True**. A failed search read as a clean pass.
- 2026-08 **testing** — a test asserting a hardcoded number passed green while the fact underneath it changed. Happened **three times in one day**.
- 2026-08 **testing** — harness with no assertion floor reported `All 2 passed`, exit 0, over code that did not exist.
- 2026-08 **schtasks** — reported `Last Result 0` while doing nothing: battery policy blocked it; bare `python` hit the Store stub.
- 2026-08-16 **schtasks market-tracker** — weekly-audit task reported `Last Result 1`, which reads as "the audit found a problem", when the .bat had never executed. **The tell was that `logs\weekly-audit.log` did not exist.**
- 2026-08-10 **netlify market-tracker** — `push-online.bat` without `full` reported success while shipping no application code. Caught Tony **three times in one day**.
- 2026-08 **windows** — `subprocess.run(text=True)` returned `stdout=None` on one emoji (cp1252 decode); the caller read that as empty output.
- 2026-08 **git** — `git commit -m` with a double quote in the message failed "pathspec did not match"; the commit simply was not there.

- 2026-08-19 **python** — a substitution reported success on ZERO matches. A script inserted a ledger entry with str.replace(), matching text containing a hyphen where the file held an em-dash. It changed nothing and printed `ledger updated: 173 lines`, exit 0. Independent grep returned `0`. The identical mistake recurred on the next attempt and printed `WARNING: F-A anchor not found, instance NOT added` - caught only because an explicit anchor assertion had been added in between. **Generalises beyond Python: any substitute-in-place that treats zero matches as success** - str.replace(), sed, PowerShell -replace, and the `Select-String -SimpleMatch` case three lines above are one shape. **Assert the content actually changed (length, or re-read and grep); never let the substitution report on itself.**
- 2026-08-19 **market-tracker** — a status check trusted git HEAD position as proof a fix had shipped. HEAD had moved from the audited commit; only re-running the actual behaviour confirmed it. **Commit metadata is a claim, not an observation.**
- 2026-08-19 **veteran** — asked to audit four ledger entries, reported the "incomplete sandbox" instance as misfiled under F-B and recommended moving it to F-E; it was already in F-E (line 95, inside F-E's span). A grep hit had been read for its text and the class asserted from assumption, not from the heading above it. Also speculated W-1 duplicated W-7 without opening W-1 (unrelated: "sandbox, then prove you touched nothing"). **A recommendation asserted from a grep hit without reading the surrounding context reads exactly like a verified finding.** Before naming the class an entry sits under, read the heading above it.
- 2026-08-19 **veteran hook** — a PreToolUse write guard passed 6/6 including a negative control, was committed (905ba9b) and pushed; a diagnostic logger added *after* those tests left a stray literal newline inside a string, `SyntaxError: unterminated string literal (line 35)`. The file had never executed since — a live Edit produced no hook log at all. Its own fail-closed guarantee lived inside a file that could not be parsed, and no test run before the last edit could have shown that. **Run `py_compile` as the first assertion, and re-run the behaviour matrix AFTER the final edit, never before it.**
- 2026-08-19 **grep market-tracker** — `grep ... | head -40` truncated mid-file, and the truncated view was read as a negative claim: "push-online.bat never copies `_redirects`". It does — `push-online.bat:84` — visible only past line 40. **Same shape as the `Select-String -SimpleMatch` line above: a limited/filtered view cannot support "it does not exist." Re-run unlimited, or use `grep -c`, before asserting absence.**
- 2026-09-18 **xtract-upload Drive connector** — `read_file_content` returned a "Table Sample Data" summary of the Bill sheet claiming 32 data rows; reported to Tony as 32 rows / 2 uploads / ₹31,51,033. The **same response** also said `Table Range: A1:S34` (header + 33 rows) — a contradicting count sitting in the same payload, explained away rather than chased. Full CSV export later surfaced row 33: an ADV AARZOO AGARWAL bill for ₹1,00,000 with an impossible-format PAN, real total ₹32,51,033. **A connector "sample" is a preview, not a completeness claim, even when it's the only thing that answered. When the same response carries two counts that disagree (a "Range" or row total vs. a returned sample), that disagreement is itself the finding — chase it before reporting any total, never explain it away.** **Test: row count from the full export (or the stated Range) must equal the row count analysed, checked before any total is reported.**
- 2026-08-21 **cloudflare market-tracker** — a `/yq` proxy Function passed a 10/10 curl security battery (403/404/400/200 all correct) while every index chart returned 400 in the real browser (`%5ENSEI`, `%5EBSESN`, `%5EGSPC`, `%5EIXIC`); curl only exercised stock tickers, never caret-prefixed index symbols. The app's own fallback then hid the 400 as "slow" by falling through to public relays. **For anything with a fallback path, a passing synthetic test says nothing — load the real client and read the network log.**
- 2026-08-21 **cloudflare market-tracker** — `cloudflare.txt`'s KEY=VALUE parser silently discarded 7 pasted lines it could not parse, including live credentials Tony believed were in use, with zero warning. Fixed by warning on unparsed non-comment lines and unexpected keys. **Any KEY=VALUE config reader should report what it threw away.**
- 2026-08-21 **cloudflare market-tracker** — a deploy script decoded wrangler's stdout as utf-8 (fixing the read side) then crashed on `print()` of an emoji against the cp1252 console — AFTER the deploy had already succeeded, so the script reported failure on a successful deploy. Sibling of the `subprocess.run(text=True)` trap above, on the way out: fix with `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` early in main.
- 2026-08-21 **tooling bash heredocs** — patching Python via `<<'PY'` heredocs corrupted backslash escapes 4 separate times in one day: `\a` silently became a BEL control character written into a live `.bat` (broke a log path), plus `\j`/`\s`/`\U` in a Windows path raising a hard `unicodeescape` error. Each cost a cycle, none announced itself. **Use raw strings or `chr(92)` in heredoc-patched Python; scan any written `.bat`/config for control characters before trusting it.**
- 2026-08-22 **librarian tooling** — FIXED same day. `Derive.ps1` gated `##COLLIDE` on `$shared.Count -ge 3` while the live index's largest real trigger overlap between any two skills was 2 — the fact was structurally dead (0/0), hiding 4 real overlapping pairs on a fact the librarian calls its answer to "will it conflict?". `acceptance.ps1` asserted only `-lt 10`, an upper bound that passes identically at 0. Fix: threshold lowered to `-ge 2` (comment in `Derive.ps1` records the measured ceiling and warns not to raise it without re-measuring); live rebuild moved COLLIDE 0 -> 4 with STALE/ORPHAN/NODESC unchanged; `acceptance.ps1` gained `10a` (`-gt 0`) alongside the old `-lt 10`. Floor proven able to fail: sandboxed copy with threshold reverted to 3 (separate `-IndexDir`, live untouched) hit `FAIL 10a` / exit 1 while the old `-lt 10` assertion still passed at zero in the same run. **A unit test on synthetic data proves the mechanism, not the threshold; check the threshold against the real data distribution, and pair any upper-bound-only assertion with a lower bound proven able to go red.**
- 2026-08-25 **powershell context-cost** — ran the pre-fix script from a backup named `context-cost.ps1.bak` to prove the fix mattered. PowerShell will not execute a file that doesn't end `.ps1`; it produced **no output** and still exited 0. Nearly read that empty result as "the old script agrees with the new one." **Rename to `.ps1` before treating any comparison run as evidence; empty output + exit 0 from a comparison script means it did not run at all.**
- 2026-08-25 **markdown windows-paths** — a memory file's path had a literal TAB where `\t` of "token-saver" should be (sitting wrong since 2026-08-22). Two repair attempts made it worse, not better, because non-raw Python string literals re-interpret `\t` on both the search AND replacement side — same mechanism as the 2026-08-21 bash-heredoc entry above (`\a`/`\j`/`\s`/`\U` corrupted on write), now hitting a *repair* of an existing corruption rather than a first write. **Build search/replace strings from `chr(92)`/`chr(9)`, not escape literals, when touching Windows paths in text files; assert the target character count (e.g. tab count = 0) afterwards, don't eyeball it.**
- 2026-08-31 **veteran market-tracker** — trimming `HANDOFF.md` from 406 to its 400-line ceiling required first confirming six measurements already lived in `HANDOFF-ARCHIVE.md` behind their `→ arch:` pointer. Ran one alternation, `grep -c "17:22:40\|5m51s\|11.8\|11:31:50\|17:46:49\|0x40010004" HANDOFF-ARCHIVE.md`, got `8`, read it as "all six present" and cut the fattest bullet. `grep -c` counts matching LINES, not per-pattern coverage — two of six matched zero times, masked because the other four matched multiple lines. Both deleted values had no other copy anywhere in the repo (`11:31:50` — the second PT30M timer expiring *inside* a Modern Standby freeze, whose loss also left the archive asserting a process was "killed immediately" when it had actually run ~10 minutes first; `17:46:49` — the arithmetic proving a 17:23:54 kill was 23 minutes early and therefore not the timer limit). Surfaced only by luck the next day, when a standing rule ("look inside before deleting") happened to open an unrelated folder that held the last surviving copy of `11:31:50`. **A deletion has no downstream detector — no failing test, no red line, nothing left to notice a wrong cut, so its verification bar must be higher than an edit's, not lower because "it's only docs." Never verify a cut with an alternation `grep -c`; loop per item against the DESTINATION before touching the source, and require an explicit per-item MISS marker: `for s in "${values[@]}"; do grep -c -- "$s" DEST | grep -qx 0 && echo "$s MISSING"; done` — re-run this way, 2 of 14 came back MISSING.** Same shape as summing a per-row tally to check completeness (a stray field hid a 26x gap elsewhere on this machine): a sum standing in for coverage. Also a sibling of this class's own definition — the alternation-count check could not have told me it had failed.
- 2026-09-18 **og-tracing** — `score.py`'s `reference()` (calibration/failure-catalogue skill, `engine/score.py:16-39`) builds its "ground truth" ink mask with `cv2.adaptiveThreshold(..., ADAPTIVE_THRESH_GAUSSIAN_C)`, and the tracer itself (`ogtrace.py:64,92,99`) uses the identical primitive to extract ink. Disclosed in SKILL.md ("reference ink mask built by the same code family as the tracer") and score.py's own docstring ("the reference is a proxy for ground truth, not ground truth"). Disclosure does not uncompromise the number: any faint ink neither adaptive-threshold pass can cross is invisible to BOTH the trace and its scorer, so recall (89.9%) cannot detect that specific failure mode by construction — same shape as the hook-guard 6/6 (F-C, 2026-08-19) and the scorer-probed-by-its-own-transcript case (F-B, 2026-08). **Quote recall/dangling/polygon-count only as a same-reference regression delta between runs (naive vs OG), never as an absolute accuracy claim, unless checked against a mask built by an independently-sourced method (manual sample trace, or a differently-thresholded second reference) on at least one patch.**

- 2026-09-09 **market-tracker test_audit** — a fix round added `expected_run_date()` to grade a build's age, and pinned it with `test_audit.py` P22-P24 — which drove `check_build` and asked whether it agreed with `expected_run_date`, the same code under test supplying its own oracle. The three passed and could not have failed. A tester caught it; P22a-P22j (`test_audit.py:570-586`) replaced them with **hand-computed calendar dates** ("Mon before the trigger -> the previous FRIDAY", "Mon 11:14, grace short by a minute -> Friday"), and the file's own comment at `:545` records that they "are the ones that matter (added 2026-09-09 after a tester showed P22-P24 below could not fail)". **An expected value derived from the function under test is not an assertion, it is a restatement. Hand-compute the oracle from the spec, or the check is decorative.** `test_origin.js:80` states the same rule positively — "nothing here restates what priceAgeTxt does, which is what keeps the check able to fail" — so the discipline existed in this repo already and the new suite did not inherit it.

- 2026-09-19 **market-tracker risk_check** — a fix round added an early `return 0` for an empty-rows crash guard in `risk_check.py`, raising the schtasks-shape question (does a new silent-success return code create risk?). Verified against the actual caller: `Risk Check.bat` (read in full) is `cd /d "%~dp0"` -> `%PY% risk_check.py` -> `echo.` -> `pause`, with zero `ERRORLEVEL`/exit-code handling anywhere in the file — confirmed by grep, no hits. Nothing on this machine reads this script's exit code; a human double-clicks it and reads the printed line, which names the cause ("but none carries a usable entry and stop... Check track-record.json, then re-run Build AI Verdicts") rather than claiming success. **Distinguishes this from every schtasks/push-online instance in this class: those were silent because an automated caller (Task Scheduler, a chained .bat) consumed the code as its only signal. An exit code is only a risk surface if something consumes it — grep the caller for ERRORLEVEL/exit-code handling before flagging a new return path as a silent-success risk, not just the return path itself.**

- 2026-09-22 **xtract-upload-gas** — HANDOFF.md documents the retired-mode stub's cached-page behaviour ("a phone still showing an OLD page gets a plain answer instead of Script function not found") as established for both v3.1's `processChecklist` and v3.5's `processCard`, but the only evidence quoted in either version's writeup is a unit test against a mock (`F2 stub saves nothing`; stub itself at `Code.gs:277-283`) — no HANDOFF/SETUP entry across two version cycles quotes an actual stale-cached phone hitting the stub and showing the message. **A stub written to catch a real external caller (a cached old page, a stale bookmark) needs one observation from that real caller, not just a unit test calling the function directly.**
- 2026-09-20 **market-tracker test_prescreen** — closing the third condition from the same-day Screener-tab review (29 tests unproven, `grep -c "prescreen|SCAN_TOP" test_*.py` was 0). Built `test_prescreen.py` (48 oracle checks) plus `mutate_prescreen.py` (15 planted mutants). First mutation run found the class's OWN failure mode live inside the new suite: a source-text check (`"ranked = prescreen(...)" in src`) was fooled by mutant M15, which commented the call out and left the text behind — same mechanism as the `Select-String -SimpleMatch` line above (matched text, not executed behaviour). Fixed by stripping comments and requiring the call inside the sliced branch (`test_prescreen.py:190-195`); re-run caught M15. Verified against disk 2026-09-20: `SCAN_TOP` at `build_analysis.py:237/1191`, `prescreen()` at `:265`, `startswith("NIFTY")` at `:300` all match what the suite asserts. **Counter-instance to this class, not a new hole: the fix is proof a source-grep check CAN be hardened against F-A by requiring it to survive an adversarial mutant that specifically defeats grep-for-text, not just requiring it to pass once.**

## F-B — The measurement corrupts its own baseline

**Shape:** the test writes into the thing it is measuring, so the number is fiction.
**Test:** copy to a sandbox, point the thing at sandbox paths, and **confirm mtimes
are unchanged afterwards**. Cold-run every benchmark or report no number at all.

- 2026-08 **librarian** — an acceptance script ran against the **live** index and wrote its own runs into the log being used as evidence for that component's performance.
- 2026-08 **benchmarking** — "26ms" measured immediately after a full warm walk of the same tree. Cold, the same operation took **1.5s -> 3.6s** and broke a timing test.
- 2026-08 **scoring** — a scorer was probed using the transcript it was itself writing, so the needles matched their own creation. It scored **100%**.
- 2026-08-21 **cloudflare market-tracker** — `cf_deploy.py` assembled its publish folder by copying `netlify-deploy\`, so the Cloudflare trial could only ever ship what the OTHER pipeline had already staged — stale code, never the newest work under test. Rewritten to assemble from the repo directly. **A second publisher built on the first one's staging output is a mirror, not an independent test target.**

## F-C — The wrong oracle question

**Shape:** the metric is only as good as the question, and a flattering question
survives review because nobody re-reads the question.
**Test:** ask *what exactly was measured, and would a useless version of this score
well on that measure?* If yes, the metric is broken before the product is.

- 2026-08 **librarian** — a router hand-scored **9/10** on "is this record plausibly related?"; the real oracle, "did the user actually open it?", scored **4%**. Same component, same data, **25x gap**, purely from the question.
- 2026-08-18 **market-tracker** — `health_check.py:80` pools open + closed calls and reports `edge +2.2%`; the app reports closed-only, `edge -5.3%`. Same file, same minute, **opposite signs**. The exit rule closes losers (84% of closed are negative) and lets winners ride, so pooled = unrealised flattery and closed-only = a sample selected for failure. **A strategy that never closed a winner would score well on the pooled measure.**
- 2026-08-19 **veteran hook** — a PreToolUse write guard keyed on payload fields `agent_name`/`subagent_type`/`agent_type`; the 6/6 test matrix was hand-written by the same author, encoding the same invented schema, so it could not falsify its own assumption. The real main-session payload carries **no agent key at all**; a captured real subagent payload carries `agent_type` + `agent_id` (measured: `agent_type='general-purpose'`, `agent_id='a1ddd1b0b41ca08f3'`). The guard only survived because `agent_type` happened to sit third in its fallback chain — luck, not verification. **A useless guard built on the same invented schema would have scored 6/6 too. Build fixtures from one captured real payload, never from the field names the code already assumes.**
- 2026-08-25 **powershell context-cost** — summed the raw token fields (input+output+cache_read+cache_write) as if they were "cost", with no source-level weighting. cache_read bills 0.1x base input, cache_write 1.25x or 2x, output 5x — confirmed from the bundled `claude-api` skill's `shared/prompt-caching.md:141`, not recall. Raw total for session a6596e7d: 1,780,590; billing-weighted: 724,444 — a 2.5x overstatement on top of a separate double-counting defect (F-D below). **A metric that adds fields billed at different rates is not a cost; ask what each field is actually priced at before summing.**
- 2026-08-25 **token-saver hook design** — the SessionStart hook prominently offers to compress the 538-word global CLAUDE.md every session. Measured: compressing it to 412 words saves ~200 tokens per cache rebuild, 0.31% of a 64,818-token startup context — ~350x smaller than one mid-session model switch's cache-rebuild cost (~70,000 tokens, see W-7 2026-08-25 below). **A useless-but-easy lever (shrink the file you can see) would score just as well on "does the hook have something to suggest" as a lever proportional to actual cost — check the lever's measured share of the total before trusting a tool's own emphasis.**

## F-D — Identity and assumption errors

**Shape:** things that are "obviously" unique or comparable, and are not.
**Test:** feed it two different things sharing a name; the same path in three
spellings; a missing property, an empty collection, and a path that does not exist.

- 2026-08 **librarian** — a filename is not an identifier. Every skill is `SKILL.md`, every app has a `HANDOFF.md`; basename matching scored two unrelated things as the same.
- 2026-08 **paths** — one path has four spellings: PowerShell writes backslash, Git Bash writes forward slash, JSON-escaping doubles separators. Compare normalised or not at all.
- 2026-08 **powershell** — `Split-Path -Parent` on a **non-existent** path returns its container; for a profile path that is the profile root. The walk descended into AppData and never returned.
- 2026-08 **powershell** — `@($missingProperty)` is `@($null)`, Count **1**, not 0.
- 2026-08 **powershell** — `Sort-Object` / `Group-Object` cannot read a hashtable key in PS 5.1. It **silently reverses** the list, no error.
- 2026-08-18 **market-tracker** — Python `round()` is banker's, so `round(3.5)` is 4. `stars` drives the Buy threshold and ledger intake while the UI shows the unrounded score: **72 of 196 intake-eligible stocks (37%) display "3.5 star" inside a ledger declaring `minStars: 4`**.
- 2026-08-21 **cloudflare market-tracker** — a "R2 Secret Access Key" pasted from the dashboard was actually the SHA-256 of the API token itself (Cloudflare's documented S3-credential derivation, verified by hashing the token and matching the pasted value). Revoking "the R2 key" would have silently killed Pages deploys with no visible causal link — R2 was never even enabled on the account. **Before revoking a credential, check whether it is a derivation of one already in use.**
- 2026-08-21 **veteran cloudflare market-tracker** — a leftover-key detector (`\b[0-9a-f]{32}\b`) matched `ACCOUNT_ID`, itself 32 hex characters, and nearly reported "leftover R2 key still present." **A pattern match is a hypothesis; compare against known-legitimate values before calling it a finding.**
- 2026-08-25 **powershell context-cost** — Claude Code writes one jsonl line per content block (thinking / text / tool_use), and every block of the same turn carries the **identical** `message.usage` object — the block is not the identity, the API call is. Session a6596e7d: 52 usage-bearing lines for 22 real API calls; 18 of 20 message ids repeated (thinking+text = 2x, thinking+tool_use+tool_use = 3x). Summing per line gave 4,240,063 vs a true 1,780,590 — 2.4x, compounding with the F-C pricing-weight defect above to ~6x total overstatement. **Worst exactly when doing real tool-use work — the case the tool exists to measure. Count distinct `message.id`, not lines; if usage-line count != distinct id count, any per-line sum is inflated.**

## F-E — The environment lies

**Shape:** a path or tool exists and is still not what you think.
**Test:** never trust a path because it exists — confirm it *contains* what you
expect. For anything scheduled or deployed, confirm it ran **and did work**, separately.

- 2026-08 **windows** — `~\Downloads` exists but is **empty**; the real folder is `D:\Download`. Hardcoded paths fail silently against a valid empty directory.
- 2026-08 **quickheal** — deletes `git.exe` when git **runs**, not when it is scanned. git "not recognized" means this before it means PATH.
- 2026-08 **claude** — skills live in two per-account caches; `~/.claude/skills` is not the whole picture.
- 2026-08 **gas** — an Apps Script web app **hangs on load, no error**, when new code adds an OAuth scope, until re-authorised.
- 2026-08-18 **network testing** — a bare `curl` to a live Netlify proxy returned `429 Edge: Too Many Requests`; with a browser User-Agent and Referer it returned **200 three times**. The probe, not the service, was broken.
- 2026-08-19 **market-tracker** — extends the entry above. A re-measured `200` through the same Netlify `/yq` proxy looked like recovery; the header read `Cache-Status: "Netlify Edge"; hit; ttl=104` — an edge **cache hit**, not a live fetch. At the same moment every fresh cache key still returned `429` with `Cache-Status: "Netlify Edge"; fwd=miss; fwd-status=429`. **A `200` through a CDN proxy is only evidence the upstream recovered if the header shows `fwd=miss`. Probe with a query key never sent before (e.g. a symbol list containing a timestamp).**

- 2026-08-19 **market-tracker** — misread a cache pair on the same `/yq` incident: dismissed a `Cache-Status: hit; ttl=104` sample as "just a cache hit, proves nothing" against a concurrent `fwd=miss; fwd-status=429`, and used that to keep calling the outage "sustained." Per RFC 9211 a `hit` is not absence of evidence — it requires the origin to have answered successfully at some prior moment to populate the cache, so it is positive proof of a PAST healthy state. `fwd=miss` only reports the CURRENT state. **The two headers describe different moments and neither refutes the other; when a cached sample and a forwarded sample disagree, that disagreement is itself the finding — the condition is intermittent, not "still down."**
- 2026-08-19 **testing market-tracker** — a sandbox copied the .py files but not the js/ folder. A real test suite then reported 3 FAILs and a crash that were purely the missing directory, and they were indistinguishable from genuine defects at a glance. **An incomplete environment does not produce no result, it produces a confident wrong one.** Copy the whole tree, or enumerate every path the code reads and confirm each exists.
- 2026-09-08 **market-tracker HANDOFF** — a durable doc's *pointers* drift while its prose stays true, and nothing tests a pointer. Two found in one pass, both verified on disk today: (a) `HANDOFF.md:253` cites `immature` at `js/picks.js:194`; it is at **`js/picks.js:347`** (the `js/core.js`→`js/lists.js` split of 2026-09-04 moved it), and `js/picks.js:371`'s own comment still says "see :194" — the code repeats the stale pointer. (b) `HANDOFF.md:391` states "**Claude cannot `git push`** (safety classifier)", contradicted by the global `CLAUDE.md` and proven false on 2026-09-07 (`gh repo create --private` + `git push -u origin main` both ran first try) — a cold pick-up session is told to hand Tony a paste line for something it can do itself. **Neither is a broken check; both are claims no check covers, and both read as verified because the surrounding paragraph is correct.** Same mechanism that turned a 58 KB memory file into a handoff naming six URLs of which five were dead. **Test: grep every `path:NNN` in the doc and assert the named symbol actually appears at that line (`sed -n 'NNNp'`), and re-check every capability sentence ("cannot X") against the last time X was attempted. `run_timer.py:69` re-checked in the same pass and is CORRECT — the drift is per-pointer, so a spot-check of one proves nothing about the rest.**
- 2026-09-09 **market-tracker HANDOFF-ARCHIVE** — follow-up to the entry above, same class one level up: the drift moved from a line number to an **index row and a count**. `HANDOFF-ARCHIVE.md` opens "Grep this file — never read it whole... Index — grep the title in the left column", so the index IS the navigation contract. After the 2026-09-08/09 fix round: (a) the new section `## The fix round of 2026-09-08 — nine guards that were never reached` (`:3669`) has **no index row**, so the only record of the current round is unreachable by the file's own documented path; (b) index row `:36` still sells the **retracted** diagnosis — "the bare-quoted-name `call` bug: the three measured forms, why invocation style was ruled out" — while the section it points at now opens with a CORRECTED block calling its own title false; (c) the section's closing line says "Suite total 447 → **502** ... 71 ... 29", but `HANDOFF.md:270-272` says **528** with audit 92 and origin 34, and counting `^\s*check\(` in `test_audit.py` returns **92** — the archive is stale, HANDOFF and the disk agree. **The prose was corrected and the index above it was not. A retraction that does not reach the navigation layer leaves the wrong version as the only one a grep-first reader sees** — and this file's stated tie-break ("if this file and HANDOFF.md disagree, HANDOFF.md is current") rescues (c) but not (a) or (b), because an absent row and a wrong summary do not read as a disagreement. **Test: after correcting any section, grep the doc's own index/TOC for that section's title and re-read the row; and re-count any total the section quotes.**
- 2026-08-25 **claude config** — `~/.claude` is **not** a git repo and `~/.claude/CLAUDE.md` carries no version control, unlike every project repo Tony works in. Overwriting or auto-compressing it (as the token-saver SessionStart hook offers to do) is permanent with no `git revert`. **Confirm `git remote -v` / repo status before treating any edit as recoverable — this machine's default assumption (checkpoint-commit exists) is false for the one file every session loads.**
- 2026-09-16 **quickheal market-tracker** — corrects the 2026-08 git.exe entry above: measured mechanism is transient QUARANTINE during first execution of an unrecognized script, not deletion. A bare control file (`@echo off` + `echo hello`) was quarantined mid-run and restored **~60s later with a new mtime**; the real target (`Morning Brief.bat`) failed its first run the same way, then completed fully exit 0 on the second run. **Not git-specific — any newly-executed `.bat`/`.exe` Quick Heal hasn't seen run before is at risk.** An earlier read of this as "the file was deleted, drop the launcher" was itself wrong — confirmed by mtime, not by re-reading the file once. **Test: treat the first run of any newly created script as a throwaway (or wait ~60s before trusting its result); a single failed first run is not evidence the file, or the launcher built on it, should be abandoned.**

- 2026-09-21 **xtract-upload-gas** — the v3.3 fix (drop the forced JSON schema for bills) was diagnosed and proved 15/15 by six reads sent via `urllib` from Tony's PC, not `UrlFetchApp` from inside Apps Script — the same gap the v3.0 sign-off already flagged as open for its 429/quota numbers, now recurring on the fix meant to close it. Two HTTP clients can differ in headers, timeouts and response handling; Apps Script's own execution of the no-schema path is still unobserved. **Test: a fix proved only by an external script calling the same API is not proven in its real execution environment — require one real Apps Script run before closing the condition.**
- 2026-09-18 **og-tracing** — `engine/score.py:90` hardcodes `IMG = r"D:\Download\3-BINNAGURIRI-7.jpg"` as the scorer's only image source; `sys.argv[1]` overrides the DXF but not the image. Same shape as the `~\Downloads`/`D:\Download` entry above — a path that only works in the folder/machine the tool was built on — but the concrete mechanism differs: this is a single-sheet default baked into a general-purpose scorer, not an empty-vs-real directory. Score any second sheet and it silently re-scores against sheet one's scan unless the constant is hand-edited. **Before scoring a new sheet with this skill, confirm `IMG` (or its replacement CLI arg) points at the sheet actually being traced.**

## F-F — The fix nobody verified against the real target

**Shape:** improvement on a proxy is not improvement.
**Test:** ask what the change was *supposed* to improve, then measure that directly
against a known-correct baseline. If no baseline exists, "this change is
unverifiable as built" is itself the finding.

- 2026-08-13 **xtract** — RapidOCR v6 produced visibly better raw OCR text and **worse** extracted field scores. Reverted. Judging on raw output would have shipped a regression.
- 2026-08 **xtract** — a Gemini fallback silently overwrote correct invoice totals with its own guesses. Constrained to blanks-only, grounded in the OCR text.
- 2026-08 **markitdown** — corrupted long digit strings (bank account numbers), invisible unless you checked that specific field.

## F-G — The guard exists, and was not reused

**Shape:** the correct logic is present and correct — and simply is not applied
everywhere it should be. Distinct from "no check": reviewing the guard finds
nothing wrong, because the defect is at the call sites.
**Test:** grep for every call site of the guard, and for every surface that renders
the guarded value. Count them. The guard is only as good as its least-wired caller.

- 2026-08-18 **market-tracker** — `js/picks.js:194` computes `immature` and uses it for the collapsed one-liner ("too soon to score") but **not** for the KPI panel at `:217`, gated on `if(s.closed)` alone. One click apart, the panel disowns and then publishes a 12% hit rate. Live in production.
- 2026-08 **market-tracker** — `scoreOf()` was written so ratings render unrounded, but Breakout and the box tab still passed `s.stars` and **disagreed with Picks about the same stock**.
- 2026-08-14 **market-tracker** — `_redirects` fixed the `Stock-Mining.html` -> `index.html` 404, but ships in `full` mode only, so data-mode publishes leave the fix absent.
- 2026-09-17 **market-tracker** — `track_record.update()`'s only missing-data guard was for a missing **price**, added after the 2026-08-08 outage ("the 76 lost calls"). It did not extend to the sibling axis, missing **fundamentals**: `build_analysis.yahoo_session()` failed and returned `(None, None)`, every stock built price-only (`src` "none"), the build exited 0 and published, and `update()` advanced `avoidRun` on any PRICED Avoid regardless of fundamentals — closing CAPLIPOINT (+4.55%) and LXCHEM (+2.08%) off a fabricated streak and false-ticking 104 open calls. **A guard scoped to the exact failure mode of the last incident does not cover a sibling failure mode of the same consumer; enumerate every data source a downstream consumer reads and confirm a guard exists per source, not per remembered failure.**

---

## F-H — The right symptom, the wrong mechanism

**Shape:** the defect is real and reproducible, but the cause named in the report is
wrong. Dangerous because the evidence looks strong, so nobody re-checks the
explanation - and a fix aimed at the named cause misses.
**Test:** state the mechanism as a prediction and try to falsify it in one line. If
the ordinary explanation produces the same observation, the exotic one is not
established. Ask: would this still happen if the mechanism I named were absent?

- 2026-08-18 **testing market-tracker** — a tester reported 37% of intake-eligible stocks entering a 4-star ledger at 3.5, and blamed **bankers rounding**. The count was right; the mechanism was not. round(3.5) is 4 under half-up too - bankers only differs at 4.5, where it gives 4 instead of 5. One line settled it: printing round() for 2.5/3.5/4.5/5.5. **The finding survived, the named cause did not.**
- 2026-08-14 **market-tracker** — a session logged a mojibake em-dash in the data. Re-checking every string field of all 759 stocks found zero occurrences: the file was clean UTF-8 and the **console** was rendering it through cp1252. Right symptom, wrong layer. Suspect the terminal before the data; read bytes and test the codepoint, never eyeball a print.
- 2026-08-19 **market-tracker** — HANDOFF.md stated Yahoo was throttling "Netlify's shared egress IP, which we do not control and **did not cause**"; the "did not cause" half was inferred from one clean control snapshot, not measured. The same control host (a request sent DIRECT from the office PC, bypassing the proxy) went `200`→`429` after ~45 minutes of the diagnosis's own repeated requests against it. **A clean control at one moment is a snapshot, not a cause; a control host can become a casualty of your own probing before you've used it as a baseline. State "not our fault" only after re-probing the control with zero of your own traffic in between.**
- 2026-08-21 **cloudflare market-tracker** — a symbol regex was widened to allow `^` (the obvious fix for index tickers), redeployed, still 400. The real blocker was an earlier path validator rejecting ANY segment containing `%`, so percent-encoded symbols (`^NSEI` -> `%5ENSEI`) died before the regex was ever reached. **When a fix does not change the symptom, the diagnosis is wrong — do not fix harder in the same place. A too-broad guard is a bug, not extra safety.**
- 2026-08-21 **cloudflare market-tracker** — a Cloudflare API token authenticated, printed the account name and a tidy table, then failed `Authentication error [code: 10000]` — read as "bad token." One GET (200) and one POST (403) against the same resource settled it in seconds: the token had Pages:Read, not Pages:Edit. **On any auth failure, issue one read and one write against the same resource before touching the credential.**

## F-I — A window is not a duration

**Shape:** a condition measured over a short window gets written into durable text
(HANDOFF.md, a code comment) with a permanent-sounding adjective — "sustained",
"never", "always" — that the window is too short to support. The doc outlives the
observation and is read later as settled fact.
**Test:** before writing a transient condition into a HANDOFF or code comment,
re-sample after a gap **at least as long as the original observation window**, and
record timestamped samples, not adjectives. If the re-sample disagrees, the
original was a snapshot, not a property.

- 2026-08-19 **market-tracker** — `/yq` returned `429` on 8 consecutive samples, 45s apart, over 5m23s (17:14:41–17:20:04 IST). Written into HANDOFF.md and a `js/core.js` comment as "sustained, no recovery." It was not sustained and the disproof was already in the collected data: at ~17:26:47 IST the same endpoint returned `200` with `Cache-Status: "Netlify Edge"; fwd=miss; fwd-status=200; stored` — a live upstream recovery (RFC 9211: `fwd` means the request reached the origin; `fwd-status` is the origin's own code) — sitting between the 17:14:41–17:20:04 block of 429s and further 429s at 17:29:39/17:30:41. **Recovered, then re-failed, inside 16 minutes: "sustained" was not under-evidenced, it was false.** Corroborated independently: the 17:29:39 sample also carried a `hit; ttl=104` on an older cache key, which per RFC 9211 requires prior successful storage — proof the origin was healthy shortly before, without even needing the fwd=200 sample. **Same root as the "did not cause" line in F-H above — a transient network read measured today (2026-08-19) and overwritten into permanent-sounding docs before a second sample existed.**
- 2026-08-21 **market-news sampler** — a 13-round sampler died silently on a dropped connection and recorded nothing about the gap — same ambiguity as the entry above, one call site over. Restarting it also reset key rotation, so it re-sent an identical query and logged a CACHE HIT next to samples that had reached the origin, indistinguishable at a glance. Fixed: seed the round index from existing rows, isolate per-round errors, record status 0 explicitly. **A gap in a long-running log is not "nothing happened," it is unrecorded — make absence visible, never silent.**

## F-J — The checker supplied what production supplies differently

**Shape:** a check is missing an input that production provides — an environment
variable, a wall clock, a second concurrent caller, an expected value — and the
checker quietly fills it from **its own context**. The check then passes, and it
passed against a world narrower than the real one in exactly the dimension the
defect lives in. Distinct from F-B: nothing is written into the measured thing;
something is *read* from the wrong place. Distinct from F-A: the check CAN fail,
just not on the axis that matters.
**Test:** list every input the check held constant rather than varied, and for each
ask **"who supplies this in production, and is it me?"** The answer "me" is the
finding. The three axes that have burned this machine: **which launcher/session runs
it, who else is running at the same time, and who computed the expected value.**

- 2026-09-08 **market-tracker windows** — an agent measured a bare `call name.bat` failing, reproduced it three ways, and wrote "the four Build/Update buttons have been dead 16 days" into FIVE files as measured fact. `NoDefaultCurrentDirectoryInExePath=1` is set in a **Claude Code session** and absent from this machine's User and Machine environments (`session: [1] user: [] machine: []`, measured 2026-09-08). The buttons were never broken for Tony; the same variable manufactured a second phantom, "the resync that could never have run". **The observer's session became the environment under test.** Caught by a tester.
- 2026-09-08 **market-tracker browser** — the first fix for a stale price firing an alert stored provenance in **module globals**, verified against a single fetch flow. Production runs **two 60-second timers** into `fetchPrices` at once (`loadAll` in core.js, `scanMovers` in views.js, the latter holding state for seconds while chunking ~759 symbols). A tester interleaved them and got a 3-day-old price firing a BUY and burning `trig.buy` **through the new guard**. Fixed by moving provenance onto the returned map as non-enumerable `fileSyms`/`ageMin` (`js/core.js:301-302`), so an overlapping fetch cannot answer for this one; missing provenance fails CLOSED. **The fix was verified under a single-actor assumption the real system does not hold.**
- 2026-09-09 **market-tracker test_audit** — the oracle case; see the F-A instance above. Same class, third axis: the expected value was supplied by the code under test.
- 2026-09-21 **xtract-upload-gas** — the JSON-schema bench that shipped v2.0 (2026-07-14) scored field accuracy on **5 SINGLE bills**; production also sends multi-bill PDFs (one real file held 15 bills, `VKA DEVELOPERS JUNE BILL.pdf`). On the live key, forced `responseMimeType`+`responseSchema` returned **1/15** bills (rest silently missing, only a run-on vendor-name field survived); the identical PDF and prompt with the schema OFF returned **15/15** bills and totals. The bench's input world (bill-count-per-PDF = 1) was narrower than production's in exactly the dimension the defect lived in, and every version since v2.0 shipped on that narrow bench for over two months unnoticed, because no one sent a multi-bill file until now. **Test: before trusting an accuracy bench as covering a feature, enumerate the input SHAPES production actually sends (page count, bill count, format) and include at least one of each — not just more samples of the same shape.**
- 2026-09-17 **vendor-whatsapp** — code and its Node fixtures both named the target tab `master`; the real sheet's tab is `MASTER DATA` (`vendor-database\HANDOFF.md`, the owner's own contract doc, already stated this). 59/59 tests, 29/29 mutants and a clean tester round 7 all passed a build that would have setup-errored on every real message, because the fixture supplied the same wrong name the code assumed instead of reading the target system's own documented contract. Found only by a later pass reading `vendor-database\HANDOFF.md` directly. Fixed + a test asserting `master` is never the tab name used. **When a build writes into another system that already has an owner and a HANDOFF/contract file, grep that file for the literal names (tabs, headers, columns) before writing fixtures — never let the fixture and the code share one author's assumption of the external schema.**

**Why this class exists rather than three entries in three classes:** those three sit
naturally in F-E, F-F and F-A respectively, and **no one of those three tests would
have found the other two**. The unifying question does. All three surfaced in one
48-hour round on one repo, all three from the same session, and every one was caught
by a tester rather than by review — **so the axis-list above is worth running by hand
before handing work to the tester, not after.**

# Validated wins

Approaches that provably worked. **Repeat these.** A ledger of only corrections
breeds caution and quietly discards methods already proven here.

## W-1 — Sandbox, then prove you touched nothing

- 2026-08-18 **testing** — copied data to `%TEMP%`, ran every probe there, then verified all seven source mtimes byte-identical and `git status` unchanged before reporting. Makes "I changed nothing" a measurement instead of a promise.
- 2026-09-16 **market-tracker compound_ops** — a "strictly read-only" CLI claim, initially flagged as asserted from reading the code, was proven with this exact method: SHA1 of all 196 repo files (excluding `.git`/`__pycache__`/`.wrangler`) before and after running all five subcommand variants including `live`. 0 files changed; `git status --short` showed only the intended new untracked files. "Read-only" is now a measurement, not a promise.

## W-2 — Zero dependencies beats a framework for a solo non-coder

- 2026-08-18 **market-tracker** — vanilla JS + stdlib Python: **294 KB gzipped total**, no build step, no node_modules, survived **five host moves with zero code changes**. A React rebuild was deleted on Tony's instruction (`ea5251e`). Do not re-pitch a framework; measure the payload first.

## W-3 — Content hashes, never mtimes, for "has this changed?"

- 2026-08 **market-tracker** — deploy skip-guard uses SHA-256 over path+bytes, fingerprint written only **after** the host confirms ready. Byte-identical content is refused. Survives touched files, clock skew and retries.

## W-4 — Distil once into a skill; never read the source again

- 2026-08 **skills** — 7 trading books into a 24 KB skill (`stock-trading-playbook`). The repeatable pattern for any long source: distil once, read the distillate forever.

## W-5 — Refuse to fit noise, even when the data is there

- 2026-08 **market-tracker** — auto-tuning judge weights against past returns was **refused outright** as noise-fitting ("how retail quants blow up"). Weights change only by reasoning from source books, stated as a thesis, judged forward. The refusal is the win.

## W-6 — Re-test a negative result as a real client before reporting it

- 2026-08-18 **testing** — see the 429 instance in F-E. Any negative network result gets a second pass with browser headers and spaced retries before it enters a report. Caught a would-be Critical false positive.

---

## W-7 — Re-verify against the real target, including your own earlier findings

**Rule:** re-checking a result against the live target, not the proxy that reported it, is also how you audit yourself — a second pass over your own prior finding can expose that it named the wrong mechanism, not just whether it shipped.

*The counter-practice to F-F: improvement on a proxy is not improvement, so re-verify against the real target.*

- 2026-08-19 **market-tracker** — re-testing the actual behaviour on the phone, not the commit, proved both High findings genuinely fixed AND live (live js grew 16,183 -> 20,166 bytes, immature appears 11x) — and the same re-verification pass exposed that one of the original findings had named the wrong mechanism (see F-H, 2026-08-18 rounding instance). **Re-verification is how you find your own errors, not just theirs.**
- 2026-08-19 **veteran hook** — the deny path of a write guard was exercised live rather than assumed: the guard table was pointed at `general-purpose`, a real subagent attempted a real Write to a scratch path, Claude Code blocked it with the guard's own verbatim message, and the target file was independently confirmed absent afterwards. Final matrix **12/12** re-run after the last edit. **Allowed-only would have proven nothing — the real target is the enforcement behaviour under a real subagent, not the assumed schema in F-C above.**
- 2026-08-22 **librarian tooling** — `acceptance.ps1`'s new `10a` floor (`##COLLIDE -gt 0`) was validated by reintroducing the fixed defect: a sandboxed copy with `Derive.ps1`'s threshold reverted to the old `-ge 3` (separate `-IndexDir`, live untouched) produced `FAIL 10a` / exit 1, while the pre-existing `10` upper-bound assertion (`-lt 10`) still passed at zero in that same run. **An assertion that has never been watched fail on the broken case is unproven; pair the new lower bound with a sandboxed run of the known-broken state before trusting it.**
- 2026-08-25 **powershell context-cost** — first reported Claude Code's cache-write TTL as 1.25x from recall (the API's 5-minute default). Wrong for this product: the transcript itself states it — `usage.cache_creation.ephemeral_1h_input_tokens` vs `ephemeral_5m_input_tokens`, and 248,962 of 248,962 write tokens in session a6596e7d were `ephemeral_1h` (2x), zero were 5m. Re-verifying against the live transcript rather than trusting the recalled default flipped the finding: cache_write was **69%** of effective session cost (cache_read 21%, output 10%) — the lever is cache-rebuild frequency, not output length. One mid-session Sonnet-5→Opus-5 switch cost ~70,000 tokens at 2x, more than every output token in the session combined. **Read the TTL field the product actually emits before pricing anything; do not assume the API's documented default carries over into a wrapper product.**

- 2026-09-16 **market-tracker compound_ops** — a diff-oracle's independence was challenged: the throwaway script claimed to have computed the expected diff before the tool was written no longer existed on disk, so the claim was a comment, not proof (same repo as the F-A 2026-09-09 test_audit instance above). Closed by reproducing it a THIRD way sharing no code with either the tool or the missing script: `git show <sha>:analysis.json | grep` for one symbol's star count (PGIL: 3 in `e50d30d`, 4 in `3505dea`, matching the reported 3*->4*), plus a raw text count of `"stars": 4`/`"stars": 5` occurrences in each snapshot (128 -> 109, matching the reported set-size line). **A missing or unverifiable independent oracle is not automatically wrong, but it is not proven either — reproduce it a third way that shares no code with either side before trusting the number again.**

## W-8 — Remove the dependency on the fact that keeps being wrong

**Shape:** when a diagnosis has already been overturned once, or rests on an
inference you cannot measure, do not pick the fix that is correct *if the diagnosis
holds*. Pick the one that is correct under **every** candidate cause — then a third
wrong diagnosis costs nothing. Same move for a doc: cite the thing that does not
drift.

- 2026-09-08 **market-tracker windows** — the bare-`call` bug was diagnosed as spaces, then as quotes, then as `NoDefaultCurrentDirectoryInExePath=1`; two of the three were wrong and the third's key step ("a scheduled run's environment lacks the variable") is explicitly marked **INFERRED, not measured** in `HANDOFF-ARCHIVE.md:3621`. The fix kept `%~dp0` on all 7 call sites **because it is correct in both environments — stated as the only reason it stays.** The fix therefore survives the diagnosis being wrong a third time. **When a mechanism has already flipped once, stop trying to be right about it and make the fix independent of it.**
- 2026-09-08 **market-tracker docs** — the 2026-09-08 F-E entry above recorded `HANDOFF.md` citing `immature` at a line number that had drifted, with `js/picks.js` repeating the stale pointer in a comment. The repair did not update the number: `js/picks.js:372` now reads *"see the `immature` definition above -- named, not line-numbered, because :194 drifted and HANDOFF..."*. **Replacing a line-number reference with a symbol name retires the whole pointer-drift class at that site instead of resetting its clock.** Prefer a grep-able name over `path:NNN` in any durable text.

## Adding to this ledger

Append only when you can state all four: **the class**, **what generalises**, **the
evidence** (path, number, quoted output, date), and **the test** that would have
caught it. Missing one means you do not have a lesson yet.

Record **false positives** too — a wrong finding costs trust faster than a miss
costs bugs. **Correct what is now wrong; do not just append.**
