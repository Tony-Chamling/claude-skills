---
name: stock-trading-playbook
description: >-
  Rules-based stock analysis and trade planning for Indian NSE/BSE cash equity, from
  nine trading classics (Darvas, O'Neil, Weinstein, Murphy, Nison, Douglas, Schwager,
  Livermore, Graham) plus Dalio, checked against Compound's measured track record.
  Use when the user asks if a stock is a buy or sell, to read a chart or set-up, plan a
  swing / short-term / long-term trade, place a stop-loss, size a position, decide
  whether to sell or hold, review a portfolio, buy an ETF or gold, asks about F&O or
  tax on share gains, logs or reviews a closed trade, or asks whether the playbook's
  rules are working.
---

# Stock Trading Playbook

*v5 · 2026-10-05 · rules carry their evidence (`reference/evidence-ledger.md`) · every
"is X a buy?" starts from `compound_ops.py check` · tested by `evals/evals.json`.*

A single, disciplined method built from nine classic books (plus Dalio's decision
rules). The books disagree on small things but agree overwhelmingly on the big ones.
This skill turns that agreement into a repeatable checklist so a decision is made on
**rules, not feelings**. What's timeless in these books is the psychology and risk
control; what's dated (tape reading, exact 1950s screening numbers, corner mechanics)
is flagged in the reference file — don't apply those literally today.

> **Read this first — what this skill is and isn't.** This is an *educational decision
> framework*, not personalised financial advice and not a promise of profit. Markets
> can do anything (Douglas: "anything can happen"). Always state assumptions, show the
> reasoning, and give the user the safe option first. Never tell the user to bet money
> they can't afford to lose. The user is non-technical — explain in plain language.

---

## The one mental model (the "stack")

Every buy decision passes **top-to-bottom** through these gates. If a gate fails, stop —
do not drop to the next one. Gates 1–8 are the shared spine of all nine books; gate 0
is the India layer (`reference/india-edge.md`).

0. **INDIA VETO** — run BEFORE the chart (surveillance, price band, results window,
   pledge, liquidity — see *Concrete rules*). The books are US-written; these are the
   Indian ways a good set-up still loses money, because the exit can't fill.

1. **MARKET DIRECTION** — Is the overall market (Nifty 50 / Sensex) in an uptrend?
   *(O'Neil's "M" — "3 of 4 stocks follow the market"; Weinstein; Murphy/Dow Theory.)*
   **Green = Nifty 50 above its 200-day MA. Red = below it** (falling makes it worse).
   Red = no new buys: watch and wait. This is the same definition Compound uses (red
   turns its Buy calls into Watch). It is a **risk** gate, not a forecast: in 19 years of
   Nifty history, red markets did no worse on average, but their bad outcomes ran ~25%
   deeper (evidence ledger E1).

2. **STAGE** — What stage is the stock in? *(Weinstein's Stage Analysis — the core filter.)*
   - **Stage 1 – Basing** (sideways after a fall): *watch, don't buy yet.*
   - **Stage 2 – Advancing** (rising, above a rising ~30-week / 150-day MA): **BUY ZONE.**
   - **Stage 3 – Top** (sideways after a rise, choppy/heavy volume): *stop buying, take profit.*
   - **Stage 4 – Declining** (falling, below a falling long MA): **NEVER buy. Sell/avoid.**
   → *Only ever buy a stock in Stage 2.*

3. **LEADERSHIP / RELATIVE STRENGTH** — Is it stronger than the market and its peers?
   *(O'Neil's "L"; Weinstein's RS line; Darvas only wanted "lively" rising stocks.)*
   Buy leaders, not laggards. A stock outperforming a falling market still has good RS.

4. **SET-UP & TIMING** — Is it breaking out of a base/box to a new high?
   *(Darvas Box breakout · O'Neil base breakout · Weinstein Stage-1→2 breakout · Murphy
   patterns · Nison candlestick trigger.)* The classic buy point is a **breakout above a
   well-formed base/resistance**, ideally near 52-week highs.

5. **VOLUME CONFIRMATION** — Is the breakout on *above-average* volume?
   *(O'Neil's "S" · Weinstein · Murphy.)* Big volume = real institutional buying. A
   breakout on weak volume is suspect.

6. **RISK FIRST — define the exit before entering** — Where is the stop, and how many
   shares? *(All nine, loudest in Schwager & Darvas.)* Decide the stop **before** you buy.
   Position size so that hitting the stop loses only a small, pre-set slice of capital.

7. **MANAGE — let winners run, cut losers fast** — Trail the stop up. Sell on a clean
   trend break or Stage 4. At **Stage 3**, a trader (swing/short) exits, while a long-term
   investor takes part profit and tightens the stop (Weinstein's trader/investor split;
   flows.md A). *(Darvas's trailing stop · Weinstein's sell-stop · every Market
   Wizard: "cut losses, cut losses, cut losses.")*

8. **PSYCHOLOGY — think in probabilities** — Any single trade can lose; the edge only
   shows over many trades. No ego, no "pet" stocks, no revenge trades. *(Douglas; Schwager.)*

---

## Pick the horizon — three playbooks

Ask the user (or infer) which horizon they mean, then apply the matching column.
The **stack above is the same**; only the chart speed, MAs, stops and exits change.

### 🟢 SWING TRADE — days to a few weeks
- **Chart:** Daily (and/or the noise-filtered Japanese charts below for trend clarity).
- **Trend filter:** 10 / 20 / 50-day moving averages stacked upward.
- **Entry:** Breakout from a short base or a bullish **candlestick trigger** (hammer,
  bullish engulfing, window/gap up) at support, in an existing uptrend.
- **Stop:** Tight — just below the breakout candle / recent swing low (often 3–7%).
- **Exit:** Take partial profit into the next resistance; trail the rest; exit at Stage 3.
  Don't marry it.
- **Best books here:** Nison (candlesticks + three-line-break/renko to cut noise),
  Murphy (short-term patterns, RSI/MACD timing), Darvas (box breakout).

### 🟡 SHORT-TERM / POSITION TRADE — weeks to a few months  *(the sweet spot of these books)*
- **Chart:** Daily for entry, **Weekly** for the trend.
- **Trend filter:** Price above a rising **30-week (~150-day) MA** = Stage 2.
- **Entry:** Stage-1→2 breakout above the base top **on heavy volume**, or the first
  pullback to the breakout level. O'Neil's base breakouts live here.
- **Stop:** The recent swing low or 2×ATR below price — the *Stop-loss* rule below.
  The base floor / box floor / 30-week MA is where the **pattern** fails, which is
  usually much further away (median 20.9% vs a 6.4% stop on 46 measured set-ups, E4).
  Never widen the stop to reach it — take a smaller position instead.
- **Exit:** Hold while it makes higher highs above the rising MA; exit when Stage 3 forms
  (MA flattens, price chops below it on volume) or the trailing stop is hit.
- **Best books here:** Weinstein (Stage Analysis), O'Neil (CAN SLIM), Darvas.

### 🔵 LONG-TERM INVESTMENT — months to years
- **Chart:** Weekly / Monthly.
- **Trend filter:** Long uptrend; price above rising 30-week & 40-week MAs.
- **Entry:** Same Stage-2 logic, but you sit through normal pullbacks as long as the
  **weekly** trend and long MA hold. Add **fundamentals**: strong, growing earnings
  (O'Neil's "C" and "A" — current + annual earnings up big), good return on equity.
- **Stop / exit:** Wide, weekly-based — so the position must be **smaller** (the stop
  decides the size, never the reverse). At **Stage 3**, take part profit and tighten the
  stop. Sell the rest on a genuine **Stage 4 breakdown** (price below a falling 30-week MA)
  or a broken multi-month trendline — not on noise.
  A pure *value* buy (Graham) uses the value-case exit instead; declare which logic
  BEFORE entry (gate 6, "entry logic = exit logic").
- **Best books here:** O'Neil (earnings + leadership), Weinstein (big-picture stages),
  Murphy (primary trend / Dow Theory).

---

## The Livermore–Graham–Dalio layer (added 2026-07-16)

Twelve rules from the 2 new books + Dalio, slotted into the stack above:

**Into gate 1 (Market direction):**
- **Leader-divergence top signal** *(Livermore)*: bull markets die one leader at a
  time, not in one blaze. When former leading stocks stall/fail to rally while the
  index still rises, that's early distribution — tighten stops everywhere.

**Into gate 4 (Set-up) — small/microcap red-flag check (India: SME & operator pumps):**
- Sudden unusual activity + anonymous bullish "sources"/tips circulating + no insider
  buying visible = **distribution in progress, not accumulation**. Livermore's insider
  playbook: buy quietly → stay silent on the rise → leak bullish stories near the top →
  sell into the buying → blame the fall on "bear raids." If the story arrives WITH the
  rise, you're the exit liquidity. Skip.

**Into gate 6 (Risk first):**
- **Entry logic = exit logic** *(the Livermore/Graham conflict, resolved)*: decide
  BEFORE entering whether this is a trend trade or a value buy. Trend trade goes
  against you → sell, period (price action was the evidence). Value buy falls → re-check
  the value case, don't panic — but NEVER flip logics mid-trade. Buying a breakout and
  then averaging down "because it's cheap now" is the supersucker play.
- **Risk-of-ruin zero** *(Dalio)*: the reason for the 1% rule — no single trade may
  ever end your ability to keep playing. A 50% loss needs a 100% gain to break even.
- **Sleeping-point sizing** *(Livermore)*: if the position keeps you checking prices at
  night, it's too big. "Sell down to the sleeping point." Human override on the formula.
- **Margin of safety — long-term lens only** *(Graham)*: quality gates check WHAT you
  buy; Graham checks WHAT YOU PAY. Quick test: earnings yield (1/PE) vs the 10-yr G-sec
  yield. Earnings yield well below the bond yield = you're paying for hope, not value.
  A wonderful company at the wrong price is a bad investment (IBM halved twice in a
  decade while being the best business of its era).

**Into gate 7 (Manage):**
- **Pyramid only into profit** *(Livermore)*: add ONLY when the last tranche shows a
  profit, each add at a higher price (for longs). First piece shows a loss → that alone
  is reason to stop, never to add.
- **Don't sell the top — sell the failed rally** *(Livermore)*: "Never try to sell at
  the top." Exit when a bounce fails to make a higher high after a reaction.

**Into gate 8 (Psychology):**
- **Two-account rule** *(Graham + Livermore)*: speculating money and investing money
  never share an account. The speculative account stays small and NEVER grows by
  "adding because it's winning" — that's when to take money out.
- **Believability weighting** *(Dalio)*: before acting on anyone's opinion — analyst,
  YouTuber, friend — two tests: verifiable track record? Can they explain their
  reasoning under questioning? Fail either → it's noise. (The anti-finfluencer rule.)
- **Never trade to fund an expense** *(Livermore)*: bets sized by need instead of
  opportunity reliably lose.
- **Issues log** *(Dalio's "Pain + Reflection = Progress" + Livermore's rulebook of
  Don'ts)*: every closed trade of the user's own — win or lose, real or paper — gets
  one line in `issues-log.md`. When the user reports a closed trade, LOG IT there before
  anything else. How the log, Compound's track record and the books change the rules:
  *How this playbook learns*, below.

---

## Concrete rules to apply (defaults — say they're adjustable)

- **Market gate:** Nifty 50 below its 200-day MA = red = "no new buys" (gate 1).
  Indices the app tracks: ^NSEI, ^BSESN, ^NSEBANK, ^CNXIT.
- **India veto (gate 0, run BEFORE the chart — any NO kills the trade):** not in
  ASM/ESM/T2T or **any** GSM stage (including Stage 0) · **stop can fill** (the circuit is
  wider than your stop; `check` reads it) · **price band** — NSE quote page, "Price Band (%)": "No Band" (an F&O
  stock, e.g. every Nifty 50 name) or 20 → pass; 2/5/10 → fail. The ±10% "circuit" a
  broker app shows for an F&O stock is a widening range, not a band. Index membership ≠
  F&O. Check on the trade day, because exchanges cut bands (E11) · no results within 5 sessions
  (`check` uses 7 calendar days; over a holiday week, count the sessions by hand) ·
  promoter pledge <20% of capital · turnover at least ₹10 cr/day. These are the India-only ways a
  good setup still loses money — a stop-loss cannot fill at a lower circuit, and
  surveillance rules can change mid-trade.
  **Confirmation, not a veto:** delivery % >50–60% on the trigger day. A strong sign of
  real buying, but the threshold is unmeasured (E10) — it ranks set-ups, it doesn't kill them.
  → **`reference/india-edge.md`** for the full framework, costs and evidence.
- **Stop-loss:** decide it before entry; never move it down. Put it where the trade is
  proven wrong — the recent swing low, or 2×ATR(14) below price (Compound's stop). If that
  lands **more than 8%** below entry (O'Neil's limit — he cuts every loss at 7–8%), the
  stock is jumpier than this method likes. That is a **warning, not a hard gate**: the
  choice is to skip it, or to accept the smaller position the 1% risk rule gives you. Never risk more than 1% just to keep the position bigger. For swings,
  often tighter (below the trigger candle). Never hold without a stop (Weinstein).
  Whether ATR stops beat the old −8% rule stop is still open (E2).
- **Trailing stop:** Once in profit, raise the stop behind the rising price (Darvas).
  "Jog along with the trend; when it reverses, run like a thief."
- **Position sizing (risk-based):** risk **1%** of the pot per trade (Compound's
  `risk_check.py` default; 2% is a ceiling, never the default).
  Shares ≈ (capital × risk%) ÷ (entry − stop). This makes a wide stop = smaller position.
  Hard limits: no single position >20% of capital · keep 25% of capital undeployed ·
  total open risk ≤6%. Run `python compound_ops.py check SYM --pot <pot>` for the share
  count. It applies the 20% cap. (`size` mirrors the browser panel and does **not** cap; it
  only warns.) Pass the real pot; the tools' 500000 default is not the user's number.
- **Reward/risk:** Prefer set-ups offering at least ~2–3× the risk to the next target —
  judged on the **net** figure. Costs plus 20% STCG turn a gross 1:2 into ~1:1.6
  (india-edge Part 4).
- **Don't overtrade** (Schwager/Darvas): commissions + churn quietly bleed the account.
- **One position, one reason:** if the reason you bought is gone, the trade is over.

---

## Candlestick & pattern quick-reference (Nison + Murphy)

**Reversal candles (strongest at support/resistance, with volume):**
- *Hammer* — small body, long lower wick, after a fall → potential bottom.
- *Shooting star* — small body, long upper wick, after a rise → potential top.
- *Bullish / bearish engulfing* — a big candle that swallows the prior one → reversal.
- *Doji* — open ≈ close → indecision; meaningful after a strong run.
- *Morning star / evening star* — 3-candle bottom / top reversals.
- *Window (gap)* — acts as support (up-gap) or resistance (down-gap).

**Western patterns (Murphy):** head-and-shoulders (top/bottom), double top/bottom,
triangles, flags, cup-with-handle (O'Neil's favourite base). Support/resistance,
trendlines, and the rule that **a broken resistance becomes support**.

**Noise filters (Nison "Beyond Candlesticks"):** *three-line break*, *renko*, and *kagi*
charts ignore time and small wiggles, drawing a new line/brick only on a meaningful move.
Great for **seeing the real trend** and avoiding whipsaws — useful for swing exits and
"is this pullback normal or a reversal?" Rule of thumb: trend is up while the chart prints
white/up lines (bricks); flip to caution when it prints the opposite colour.

---

## Psychology checklist (Douglas + Schwager) — run before any trade

- Am I trading my **plan**, or reacting to news / a tip / FOMO? (Tips lose — Darvas.)
- Have I **defined the risk** and accepted it *before* entering?
- Am I treating this as **one of many** trades (probabilities), not a must-win?
- Is ego involved — averaging down on a loser, or holding to "be right"? → Don't.
- Will I follow my stop **mechanically** if it's hit? (If not, I shouldn't be in.)

---

## How this connects to Compound (`C:\Users\MIS Lakshman\market-tracker`)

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
this skill. This skill changes its rules only through the evidence process below. Never
edit one just to match the other without an evidence-ledger entry.

---

## When the user asks "is X a buy?" — respond like this

1. Name the **horizon** (swing / short / long) — ask if unclear.
2. **Get dated data first.** Run `python compound_ops.py check SYM --pot <pot>` from
   `C:\Users\MIS Lakshman\market-tracker`. It prints gates 0–6 from Compound's own row:
   band, GSM, whether the stop can fill, turnover, results window, market gate, stage,
   set-up, volume, stop, the 8% line, the size at 1% risk (capped at 20% of the pot) and
   the fundamentals, all dated. It recomputes nothing. A **STALE** line in its header means
   the data is old: say so, and don't quote its levels as today's. Market-only question
   ("is the market good for buying?") → `python compound_ops.py check` with no symbol.
   Stock not in Compound → fetch candles and state their date (or add it to
   `watchlist.txt` so the next build rates it). **Never quote a price, average or level
   from memory.** No fresh data → give the method and say the levels need data. `check`
   shows the **last build's price** (Compound builds twice a day; the date is in the
   header), not a live quote. Live quotes elsewhere are ~15 min delayed.
3. **Start from that report.** Its "not measured" lines (ASM/T2T, pledge, delivery %,
   results dates below 4★) are checks still owed by hand, never passes. One stock must not
   get two different stops from two systems, so use Compound's.
4. Read the **India veto** (gate 0), then walk the **stack** gate by gate, out loud.
5. Ask the **psychology checklist** questions in one or two lines.
6. Verdict, in the playbook's voice: "By these rules it **qualifies** / it's a **pass**
   (gate N fails)", with entry, stop, invalidation level and share count at 1% risk
   (capped at 20% of the pot). "No FAIL, but checks owed" is **not** a qualify: name the
   owed checks.
   Never a bare "buy". This is an educational rules framework, not personal financial
   advice, and Claude is not a licensed adviser — say so in one line.
7. If `check` prints a **LEARNING LOOP** block (a ledger re-check date has arrived), add
   one line saying so and offer the review. After the review, re-date or remove that row
   in the ledger's *Next re-checks* table.

## "Which stocks qualify right now?"

Run `python compound_ops.py ready [--top N]` (from `market-tracker`). It lists every stock
with no gate-0 FAIL in Stage 2, in Compound's rank order, using the **same** veto as
`check` (oracle RD10; a tester rebuilt it from raw fields and got the identical 252 names).
It flags: **UNMEASURED band/GSM/fill/turnover** (not a pass, so check by hand) · a stop
beyond the 8% line · results in 8–10 days (count the sessions) or no date (check NSE) ·
box state · expanding volume. **On any day the gate isn't green, the report is titled
"WATCHLIST ONLY - NOT BUYABLE TODAY" and the answer is "none qualify today"**: present it
as names to watch, never as buys. Only a green gate earns the "READY LIST" title. For any name the user picks, run `check SYM --pot <pot>` before discussing an entry.
Every name still owes ASM/ESM/T2T and pledge checks by hand.

## Every other question → `reference/flows.md`

- **"Should I sell / hold X?"**: ordered sell triggers, trend vs value exits, trailing
  the stop (section A).
- **"Review my portfolio"**: Compound's paper book vs the user's real holdings; open
  risk ≤6%, position ≤20%, cash ≥25%, troubled positions first (section B).
- **Before any entry**: the trade-plan card, which becomes the issues-log line at exit
  (section C).
- **ETFs, gold coins, digital gold, SGBs** (section D) · **F&O, mutual funds, crypto**:
  out of scope, say so (section E).

---

## How this playbook learns

**Evidence, in order of weight:**
1. **Compound's forward track record:** `python compound_ops.py judges` (run from
   `market-tracker`). Always repeat its caveats. Never quote its numbers from memory —
   re-run it.
2. **The user's own closed trades:** `issues-log.md`.
3. **The books:** `reference/book-playbooks.md`. New books are distilled with `book-forge`,
   never read into a session.

**Where findings live:** `reference/evidence-ledger.md`. Every measurement that bears on a
rule goes there, dated, with its sample size, the command that re-runs it, and a status
(SETTLED / OPEN / REJECTED). Numbers are point-in-time and always dated. A number in a
doc goes stale quietly, so re-run before relying on one.

**The bar — a rule changes only when ALL of these hold:**
- The test and its pass mark were written in the ledger **before** looking at the result.
- It uses forward data, benchmarked to the Nifty over the same holding periods.
- Each side has **n ≥ 30 settled**, and the two sides differ **only** in the rule being
  tested. A comparison confounded with another change is OPEN, not a verdict (see E2).
- It holds in more than one market regime, or the rule is explicitly limited to one.
- It never tunes weights to fit past returns.

A result that fails the bar stays **OPEN**, with what would settle it. A rejected idea
stays in the ledger with its reason, so it isn't re-pitched. **Settled refusals** (for
example tuning weights, E8) stay refused unless the user explicitly overturns one. If
they ask, say what the evidence shows and that the refusal is settled, and let them
decide. Record their call in the ledger as theirs.

**When the loop runs:**
- The user reports a closed trade → log it in `issues-log.md` first.
- "Review the playbook" / "is it working?" / every 5 logged trades / any passed re-check
  date → run `judges`, read the issues log, walk the ledger's OPEN items, and propose
  only the changes that clear the bar.
- When a rule changes → edit this file, add a row to the ledger's change log, and bump
  the version line at the top.
- **Before and after ANY edit to this skill** → the `tester` agent runs
  `evals/evals.json` and the score goes into the ledger's change log. A change that
  lowers the score is reverted or fixed before it ships. When a real question exposes a
  gap, add it as a new eval first, so the gap can't quietly come back.

See `reference/book-playbooks.md` for the full per-book breakdown and exact rules.
See `reference/evidence-ledger.md` for what the data says about each rule, and what's due.
See `reference/india-edge.md` for NSE/BSE market structure — circuit filters, ASM/GSM,
delivery %, the real cost stack, the results calendar, and what the Indian evidence does
and doesn't support. The books are US-written; that file is what changes here.
