# Self-Correcting Loop — reference

## The loop

1. Run the app at the highest reachable level (below).
2. Read the *actual* output — console, network, terminal, test assertions.
3. Find the root cause (not the symptom).
4. Fix the exact lines.
5. Re-run. Max **5 honest attempts**, then take the exit ramp.

Never fake a fix. Never hide an error. Never claim a level you didn't run.

## Verification levels — say which one you achieved

| Level | Name | Proves | How |
|---|---|---|---|
| **L1** | Parses | No syntax errors | `node --check`, `python -m py_compile`, HTML loads without parse errors |
| **L2** | Logic runs | Data flows, DOM updates, branches behave, "Done means" checks pass | jsdom (`pretendToBeVisual:true`) + stubbed `fetch`; test **every main branch** (e.g. day AND night, add AND inclusive) |
| **L3** | Looks & feels right | Visual layout, animation feel, real clicks | A real browser with a display — the owner's machine, or Claude Code opening the file locally |

**Environment map:** claude.ai sandbox → max **L2** (no display; never claim L3 here).
Claude Code on the owner's Windows → **L3** possible (open the file / run the app for
real). The delivery message states the level and its limit in one line, e.g.:
*"Verified at L2 — logic proven with 14/14 checks; how the animation feels is yours to judge."*

## Tests are deliverables

- Write the test file as `test_<app>.js` / `test_<app>.py`, asserting the Phase-1
  "Done means" checks plus every main branch.
- Ship it with the app. It is the app's permanent regression net.
- On any improve/fix job: **run the shipped test first** (green baseline), then build,
  then old checks + new checks must all pass. No shipped test (v1 app)? Write one from
  observed behaviour before changing anything.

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

The L2 test should verify it: dispatch a fake `ErrorEvent` and assert the box appears
with the message.

## Failure exit ramp (after 5 honest attempts)

1. **Revert** to the last version that passed its checks.
2. **Deliver the working subset.** The broken feature is *visibly* disabled — a real
   greyed-out control or a "not available yet" label. Never commented-out fakery that
   pretends the feature doesn't exist.
3. **Log an anti-pattern** to `playbook.json` (what was tried, why it failed) so no
   future session repeats the same dead end.
4. **Explain plainly:** what works, what doesn't, and the honest options (different
   approach, different stack, or drop the feature).
