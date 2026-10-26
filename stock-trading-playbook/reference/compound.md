# How this connects to Compound (`C:\Users\MIS Lakshman\market-tracker`)

*Moved out of SKILL.md on 2026-10-26 so SKILL.md stays short enough to survive compaction. Paths are from the skill folder.*

Compound is this playbook running every day as code. Read its `HANDOFF.md` before
proposing any app change; decisions settled there are not re-opened from here.

**Already built:** market gate (Nifty vs 200-DMA; red turns Buy into Watch) · Weinstein stage
from the 150-day MA · near-52-week-high and breakout-volume scoring (≥1.5× average near
the highs) · 4 O'Neil fundamental gates · a 6-judge panel (Weinstein, O'Neil, Livermore,
Nison, Graham, Sector) weighted by horizon · 2×ATR stops (under test against the −8% rule
stop) · risk-based sizing (1% / 20% / 25% reserve) · a forward-only track record
benchmarked to the Nifty · NSE circuit bands + GSM + whether each stop can fill · a
results calendar for ≥4★ stocks · `compound_ops.py check SYM`, this playbook's gates
for one stock · `compound_ops.py ready`, the shortlist (same veto).

**Settled there — don't re-pitch:** tuning judge weights to past returns (refused — it
fits noise) · the volume *dry-up* reading is shown, never scored · the per-company
screener.in download · market cycle and sector are context, never a filter.

**Not built yet (ideas only, need a ledger test first):** a delivery-% badge (E10) ·
Livermore leader-divergence (Compound: "source it or drop it").

**Which way changes flow:** Compound changes its judge weights only by reasoning from
this skill. This skill changes its rules only through the evidence process in
`reference/learning-loop.md`. Never
edit one just to match the other without an evidence-ledger entry.
