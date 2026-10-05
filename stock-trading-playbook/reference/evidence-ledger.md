# Evidence ledger — what the data says about each rule

The memory of the learning loop in SKILL.md (*How this playbook learns*). One entry per
rule-relevant question. Every number is **point-in-time and dated**. Re-run the command
before relying on it, because a copied number goes stale quietly.

**Status:** SETTLED (meets the bar, or settled by reasoning and labelled so) · OPEN
(evidence so far, plus what would settle it) · REJECTED (tested and refused, kept here so
it isn't re-pitched).

**Main source:** Compound's forward track record, read with
`python compound_ops.py judges` from `C:\Users\MIS Lakshman\market-tracker`. Compound's
proofs live in its `HANDOFF-ARCHIVE.md`; `grep -n "<anchor>"` there, never read it whole.

---

## Next re-checks

| When | What | How |
|---|---|---|
| **2026-10-23** | First calls reach the 90-day horizon (record opened 2026-07-25). The first read on the **judges**, not just the exits. Re-run E3. | `judges`; Compound archive anchor `Are the exits eating the edge` |
| **Nifty closes above its 200-DMA** | The green side of E1 can start filling. Note the date here. | `judges` → HISTORY "market gate" line |
| **Every 5 trades in `issues-log.md`** | Pattern review (same rule broken 3×?) | read `issues-log.md` |
| **Monthly** | Re-run `judges`; add a dated line to any entry whose numbers moved | `judges` |

---

## Snapshot — 2026-10-05 `judges` (record window 2026-07-25 → 2026-10-01)

Closed 304 · hit rate 7.90% · avg −4.84% · Nifty over the same holds −2.27% · **edge
−2.57%** · average hold 19 days · **matured 0** (no call has reached its 90-day horizon) ·
market gate **RED in every snapshot** (red since 2026-07-23).

**What this can and can't tell you:** it measures the **exit rules** in **one regime**. It
can't yet judge the six judges or the star ratings. Nothing in this snapshot clears the
bar for a rule change on its own.

---

## E1 — Market gate: does red mean "don't buy"? · OPEN for picks, SETTLED for indices

- **Index test, 19 years** (Compound, 2026-08-14; anchor `REJECTED: blocking 4★ intake`).
  Forward 60-session returns, Nifty below a falling 200-DMA vs above it, excluding the
  2008/09 and 2020 crash-bounces: Nifty **2.68% vs 1.92%** · Midcap 50 **3.31% vs 3.05%**
  · win rate ~62–64% both · worst-decile midcap **−11.6% vs −9.2%**. → Red is **not worse
  on average; its left tail is ~25% fatter.** The gate predicts risk, not direction.
- **Picks, live** (2026-10-01): all 304 closed Compound calls were opened under a red
  gate. Edge −2.57% vs the Nifty. There is no green side to compare against.
- **Rule now:** red = no new buys (SKILL.md gate 1). This matches Compound, which turns
  Buy into Watch on red and still paper-tracks 4★ names so the test can run. Blocking
  that paper tracking was REJECTED.
- **Settles when:** ≥30 settled green-gate calls vs ≥30 red-gate calls under the same exit
  rule. Pass mark (written 2026-10-05): green-gate calls beat red-gate calls on edge vs
  Nifty by ≥2 percentage points → keep "no new buys on red". Otherwise → relax gate 1 to
  "half size on red".

## E2 — ATR stops vs the old −8% rule stop · OPEN (confounded)

- Stops: **ATR** = price − 2×ATR(14), no cap · **rule** = 20-bar swing low, floored at −8%.
  ATR has been in force since 2026-08-08 (Tony's call). Each call is stamped once, at
  open, with `stopSrc`.
- 2026-10-01: rule n=111, hit 18.0%, avg −4.10%, 42 stopped (38%) · ATR n=193, hit 2.1%,
  avg −5.27%, 92 stopped (48%).
- **Not a verdict:** nearly every ATR call is also an `avoid3` call (exit rule changed
  2026-08-11; avoid3 n=189), and they come from a later period. ATR, the exit rule and the
  calendar move together. Note `compound_ops.py size` labels the rule figures "same
  window" — they are not a controlled comparison.
- **Settles when:** ATR vs rule compared on calls with the **same** exit rule and
  overlapping dates, n ≥ 30 each. Needs a stop × exit-rule split in `track_record.py`'s
  summary, which doesn't exist yet. Pass mark (written 2026-10-05): ATR keeps the job if it
  stops out less often **and** its average loss per stop-out is no worse.
- **Rule now:** stop = swing low or 2×ATR; beyond ~8% below entry → size smaller or skip.
- **Blind spot:** Compound stamps each stop once, at open, and never trails it. So none
  of its evidence covers the playbook's **trailing**-stop rule (gate 7, Darvas). Only the
  user's own logged trades can test that.

## E3 — Are the exits leaking the edge? · OPEN, re-check 2026-10-23

- 2026-09-30 (before the split fix; anchor `Are the exits eating the edge`): 272 closed
  calls, held to that day **−6.89%** vs as sold **−5.02%**. Stopped-out calls held
  −9.84% vs sold −7.90%; 11 of 127 were back above entry.
- → Selling on the rules **saved** money. The exits are not the leak.
- 2026-10-01 by exit: turned-Avoid n=170, avg −2.33% · stopped out n=134, avg −8.03%
  (hit 0%).
- **Compound's own rule:** no exit-rule changes before the 2026-10-23 re-run.

## E4 — The pattern floor is not the stop · SETTLED

- 2026-08-13, 46 live set-ups: the box floor sat below the app's real stop in **46 of
  46**, median **20.9% vs 6.4%** (NAVINFLUOR −25.8% vs −6.5%). Using the floor as the stop
  triples the risk per trade.
- **Rule:** the stop is where the risk rule says leave; the floor is where the pattern
  breaks. Wide base → smaller position, never a wider stop.

## E5 — Opening Range Breakout as an entry filter · REJECTED

- Tested on 177 real calls (Compound, 2026-08-14; anchor `REJECTED: Opening Range
  Breakout`). The signal was noise, and its sign flipped from day to day. Don't add it.

## E6 — Do 5★ calls beat 4★? · OPEN (n too small)

- 2026-10-01: 4★ n=294, hit 7.8%, avg −4.79% · 5★ n=10, hit 10.0%, avg −6.49%.
- n=10 can't be acted on, and matured = 0, so this measures exits, not ratings. Compound's
  shadow book (exits switched off) is the better read once calls mature.

## E7 — Exit after 1 Avoid vs 3 Avoids · OPEN (not controlled)

- 2026-10-01: avoid1 n=115, hit 17.4%, avg −4.20% · avoid3 n=189, hit 2.1%, avg −5.23%.
- Different periods, and confounded with E2. Re-read at the 2026-10-23 re-run.

## E8 — Tuning judge weights to past returns · REJECTED

- Refused in Compound (HANDOFF): it fits noise. Since then there has also been no matured
  call and only one regime, so there is nothing clean to fit to. Rules change only through
  the bar in SKILL.md.

## E9 — Volume · SETTLED by reasoning (not measured)

- Scored: a session in the last 5 with volume ≥1.5× the ~50-day average, while the stock
  is within 10% of its 52-week high (O'Neil "S"; `build_analysis.py` `vol_conf`). Shown but not scored: the dry-up reading (10-day ÷ 50-day volume).
  Volume should dry up **through** a base and expand **on** the break (Darvas, O'Neil), so
  volume expanding under the line is as often distribution as accumulation.

## E10 — Delivery % >50–60% on the trigger day · OPEN (unmeasured)

- The threshold has no measured source. India-edge's 70%-vs-22% table is illustrative.
  **Demoted from veto to confirmation on 2026-10-05.**
- **Settles when:** delivery % (from the NSE bhavcopy) is joined to Compound's calls, and
  breakouts at ≥50% vs <50% delivery are compared forward, n ≥ 30 each. Pass mark
  (written 2026-10-05): the ≥50% group beats the <50% group on edge by ≥2 percentage
  points → promote it back to a veto.

## E11 — Price band check · SETTLED (primary sources, 2026-10-05)

- **The old rule was wrong.** "20% band (not 2/5/10%)" rejected every F&O stock,
  including the whole Nifty 50, because those stocks have **no fixed band**. Two
  independent checks reached the same answer, each starting from a different primary
  source (one NSE-first, one SEBI/broker-first).
- **SEBI Master Circular, Dec 2024, Ch. 1:** para 2.3.1 sets bands of up to 20% "except
  for the scrips on which derivatives products are available". Para 2.5.2 gives those
  scrips a dynamic band at 10% of the previous close. Para 2.5.3 (SEBI, May 2024; NSE
  FAOP/63405, live 19 Aug 2024) widens it in steps of 5, 5, 3, 3, then 2%, after 15 / 30 /
  60-minute cooling-offs. A flex triggers on 50 trades from 10 client codes and 3 brokers
  at ≥9.90% (NSE FAOP/62241, live 3 Jun 2024).
- **NSE live data:** `nsearchives.nseindia.com/content/equities/sec_list.csv` (dated
  1 Oct 2026) lists all 213 F&O stocks as "No Band". Every other stock is 2/5/10/20%,
  plus 40% on rights entitlements (the `-RE` series). The RELIANCE quote on 5 Oct 2026
  showed "Price Band (%): No Band" with upper/lower = ±10% of the previous close, and that
  ±10% is what a broker app shows as its "circuit".
- **Trap:** being in an index is NOT the same as being in F&O. A stock that is only an
  index constituent, with no F&O of its own, keeps a fixed band (SEBI CIR/MRD/DP/04/2014).
  On 5 Oct 2026, three Nifty Next 50 names were not in F&O (TATACAP, TMCV, VAML), and
  TATACAP was on a **10%** band, so it fails the veto.
- **How to check:** NSE quote page → "Price Band (%)". "No Band" or 20 → pass; 2, 5 or
  10 → fail. Check it on the trade day. Bulk check: the `sec_list.csv` file above (free,
  daily).
- **Re-verify** if SEBI issues a new stock-exchange master circular.

## E12 — "The market gate turns a −70% drawdown into a survivable one" · REMOVED (unmeasured)

- The momentum numbers (~14% CAGR, −70% max drawdown) come from a cited study. The
  claim that the gate fixes them was never measured. Removed from india-edge 2026-10-05.
  E1 is the measured version.

---

## Change log

| Date | Version | What changed | Evidence |
|---|---|---|---|
| 2026-07-16 | v2 | Livermore, Graham and Dalio layer; issues log | books |
| 2026-08-10 | v3 | India layer (`india-edge.md`, 6-point veto) | primary sources |
| 2026-10-05 | v4 | One market-gate definition (Nifty vs 200-DMA, matches Compound) · one stop rule (swing low / 2×ATR, 8% line → size down; floor ≠ stop) · sizing aligned to 1% / 20% / 25% reserve / 6% open risk · India veto made gate 0 · delivery % demoted to confirmation · price-band rule corrected for F&O stocks · Compound section rewritten · "is X a buy?" requires dated data and reads Compound first · this ledger and the learning bar added | E1, E2, E4, E9, E10, E11, E12 |
