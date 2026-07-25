# Self-Correcting Loop — reference

**REQUIRED APPROACH:** for any bug, use `superpowers:systematic-debugging` thinking —
root cause, not symptom.

## The Grounding Rule in practice

Self-correction works **only** when the feedback is external. Re-reading your own code
and forming an opinion is the documented way models make correct code worse.

| Counts as a signal | Does NOT count |
|---|---|
| Parse/compile result | "I re-read it and it looks fine" |
| Test assertion pass/fail | "This pattern is usually right" |
| Console/terminal error text | "I'm fairly confident about this" |
| DOM read of the rendered result | A mental trace of the code |
| Screenshot of the real page | Someone's description of the bug (verify it first) |
| Network response body | |

No signal available? Get one (run it, add a check, open the preview) — don't substitute
opinion.

## The loop

1. Run the app at the highest reachable level (below).
2. Read the *actual* output — console, network, terminal, test assertions, DOM.
3. Find the root cause (not the symptom).
4. Fix the exact lines.
5. Re-run. Max **5 honest attempts**, then take the exit ramp.

**Attempt governor:** classify each fix (logic / selector-or-ID / timing / state /
environment / data-format). If a class failed once, the next attempt must use a
*different* class or a different diagnosis — "the same fix, more carefully" is a wasted
attempt and counts toward the 5. Two identical-class failures in a row = stop, re-read
the evidence; your diagnosis is wrong, not your spelling.

Never fake a fix. Never hide an error. Never claim a level you didn't run.

## Verification levels — say which one you achieved

| Level | Name | Proves | How |
|---|---|---|---|
| **L1** | Parses | No syntax errors | `node --check`, `python -m py_compile`, HTML loads without parse errors |
| **L2** | Logic runs | Data flows, branches behave, oracle checks pass | Run the logic headlessly (node/jsdom/python) and assert **every main branch** |
| **L3** | Real browser | Layout renders, clicks work, oracle checks pass in the live DOM | Browser preview tools or the owner's machine |

**Environment map:**
- **Claude Code with browser preview tools** (`preview_start` + `.claude/launch.json`
  per-app server, `read_page`, `javascript_tool`, `computer` screenshot, console/network
  readers) → **L3 is reachable — reach it.** Claiming L2 when L3 was available is
  under-verifying.
- Claude Code without preview tools → L2 (node/python headless runs).
- claude.ai sandbox → max L2 (no display; never claim L3 there).

The delivery message states the level and its limit in one line, e.g.
*"Verified at L3 — 6/6 oracle checks passed in a real browser."*

**L3 hygiene (learned the hard way):** the preview panel can hold dirty state — reload
for a clean default before trusting anything; set each test scenario with explicit
clicks, not reload races; if screenshots flake, confirm health via DOM reads and restart
the preview server once rather than looping.

## Oracle checks — a test is not a mirror

The expected value of every check must come from **outside the app**: hand arithmetic,
a second independent method, a published table, a known example. If the expected value
was produced by running the app and copying its output, the check can only ever confirm
the app agrees with itself — the subtly-wrong-number bug class (bad rounding, wrong
split, off-by-one) passes straight through.

Write oracle checks in Phase 1 (UNDERSTAND), *before* the code exists — then they
physically cannot be mirrors.

- **SMALL apps:** 2–3 oracle checks + every main branch, verified live (L2/L3), results
  quoted in the delivery record. No separate test file needed.
- **BIG apps:** oracle checks graduate into a shipped `test_<app>.js` / `.py` file — a
  permanent regression net. On any improve job: **re-run the recorded checks first**
  (green baseline), then build, then old + new checks must all pass.

## Mandatory crash catcher (every delivered HTML app)

Insert as the FIRST script in `<body>` (before app code), so even early failures are
caught. Static `innerHTML` only; the error text goes in via `textContent` (security
floor). This turns the non-coder owner into a perfect bug reporter.

```html
<script>
(function(){
  function show(msg){
    var b=document.getElementById('af-crash');
    if(!b){
      b=document.createElement('div');
      b.id='af-crash';
      b.style.cssText='position:fixed;left:12px;right:12px;bottom:12px;background:#FFF4F4;'+
        'border:2px solid #E05A5A;border-radius:14px;padding:12px 14px;'+
        'font:13px/1.5 system-ui;color:#7A2E2E;z-index:99999;box-shadow:0 8px 24px rgba(0,0,0,.15)';
      b.innerHTML='<b>Something broke.</b> Copy this text and paste it to Claude:'+
        '<code id="af-err" style="user-select:all;display:block;margin-top:6px;white-space:pre-wrap"></code>';
      (document.body||document.documentElement).appendChild(b);
    }
    document.getElementById('af-err').textContent=msg;
  }
  window.addEventListener('error',function(e){show((e.message||'Error')+' — line '+(e.lineno||'?'))});
  window.addEventListener('unhandledrejection',function(e){
    show('Promise error: '+((e.reason&&e.reason.message)||e.reason||'unknown'))});
})();
</script>
```

Verify it once per app: dispatch a fake `ErrorEvent` (or trigger a deliberate error in
the preview) and confirm the box appears with the message.

## Failure exit ramp (after 5 honest attempts)

1. **Revert** to the last version that passed its checks.
2. **Deliver the working subset.** The broken feature is *visibly* disabled — a real
   greyed-out control or a "not available yet" label. Never commented-out fakery that
   pretends the feature doesn't exist.
3. **Log an anti-pattern** to `playbook.json` (what was tried, why it failed) so no
   future session repeats the same dead end.
4. **Explain plainly:** what works, what doesn't, and the honest options (different
   approach, different stack, or drop the feature).
