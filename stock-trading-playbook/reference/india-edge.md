# The India Edge — market structure, vetoes and setups the books don't cover

Researched 2026-08-10 from primary sources (SEBI, NSE, Zerodha charges page, NSE
research papers) plus peer-reviewed studies. The nine books in `book-playbooks.md`
were written for US markets. Everything below is what changes when you trade **NSE/BSE
cash equity** — and most of it is invisible to a trader working only from a chart.

**Rule of thumb:** the books tell you *what* to buy. This file tells you *what will stop
you from getting out*. In India the exit is the hard part, not the entry.

> **Verification status (2026-10-05 primary-source sweep, ledger E13).** Re-verified:
> Part 1 (price band, results notice), Part 2 (surveillance, T2T, settlement, auctions),
> Part 4 (every cost and tax line), Part 5.3–5.6 (results timing, board-meeting notice,
> pledge). **Not re-verified** (the sweep hit the usage limit): Part 3's data-source
> details, Part 5.2 (Nifty200 Momentum 30 method), Part 6 (seasonality and momentum
> figures), Part 7 (SEBI F&O loss figures). Those were last checked 2026-08-10. Treat
> them as dated, and re-run them when quota allows.

---

## PART 1 — The pre-trade veto checklist (run BEFORE looking at the chart)

Any single **NO** kills the trade. These are cheap to check and they prevent the losses
that no stop-loss can protect you from.

| # | Check | Pass condition | Where |
|---|---|---|---|
| 1 | **Market gate** | Nifty 50 above its 200-DMA (green). Same definition as Compound | any chart; Compound's gate pill |
| 2 | **Surveillance** | NOT in ASM / GSM / ESM / T2T | NSE & BSE surveillance lists; Trendlyne ASM dashboard |
| 3 | **Price band** | NSE "Price Band (%)": "No Band" (F&O stock) or 20 → pass; 2/5/10 → fail. Index membership ≠ F&O (TATACAP: Nifty Next 50, 10% band). Check on the trade day | NSE quote page; `sec_list.csv` (ledger E11) |
| 4 | **Event window** | No board meeting / results within 5 sessions | NSE-BSE board meeting intimations |
| 5 | **Promoter pledge** | <20% of total capital encumbered | company shareholding disclosures |
| 6 | **Liquidity** | Turnover at least ₹10 crore/day (**rupees, not share count**) | `check` (Compound's 50-day average) / any screener |
| 7 | **Size** | Risk 1% per trade · position ≤20% of capital · 25% of capital undeployed · total open risk ≤6% | `compound_ops.py check SYM --pot N` (applies the cap) |

Check 1 is O'Neil's "M". It is a **risk** gate, not a forecast (evidence ledger E1), and
it's the one retail traders skip. Checks 2–6 are India-only.

**Confirmation, not a veto:** delivery % >50–60% on the breakout/trigger day (Part 3). It
is a strong sign of real buying, but the threshold is unmeasured (ledger E10). It ranks
set-ups; it doesn't kill them.

---

## PART 2 — The four India-only risks

### 2.1 Circuit filters — the reason your stop-loss can fail completely

Every NSE stock **outside the F&O segment** carries a daily price band of **2%, 5%, 10%
or 20%**, measured from the previous close. Orders outside the band are **rejected by the
exchange**. Exchanges revise bands (NSE ~5 PM, BSE ~6:45 AM), so a 20% stock can be cut to
5% or 2%.

**F&O stocks are different — no fixed band.** A stock with its own futures/options (every
Nifty 50 name) gets a *dynamic* operating range instead. It starts at ±10% of yesterday's
close and flexes in steps of 5, 5, 3, 3, then 2% after cooling-off periods (SEBI Master
Circular, Dec 2024, para 2.5; NSE price-bands page). Since 18 Nov 2024 the range **slides**
in the direction of the move rather than just widening (NSE/FAOP/64995). Broker apps, and
NSE's own quote page, show this range as upper/lower limits, which makes it look like a
10% band. It isn't one: only the "Price Band (%)" field tells the two apart, so **never
infer the band from the upper/lower prices.** A stock that is only *in* a
derivatives index, with no F&O of its own, still gets a normal band (SEBI, Feb 2014).
Practical upshot: an F&O stock can stall at the edge of its range during a cooling-off
period, but it can't sit locked at a lower circuit for days. Its exit risk is mostly a
gap, not a trapdoor.

The consequence nobody writes about: when a stock hits its **lower circuit**, sellers are
queued but there are no buyers at that price. **Your stop-loss does not fill.** You are
locked in, and the stock can open at another lower circuit the next day, and the day
after. A 5% band on a falling stock is a trapdoor with three floors.

This is not a tail risk — it is routine in small/midcaps on bad news.

**Rules:**
- For swings, trade only F&O stocks or 20%-band stocks. A narrow band (2/5/10%) signals
  the exchange already thinks the stock is dangerous. Re-check the band on the trade day.
- Never assume a stop = a guaranteed exit. It is an *instruction*, not a fill.
- GTT (Zerodha/Groww/AngelOne) is worse than it looks: it is a **trigger that places a
  limit order** when it fires. In a gap-down or a circuit lock, that limit order sits
  unfilled. GTT is convenience, not protection.

### 2.2 ASM / GSM / ESM — the rules can change mid-trade

NSE and BSE move volatile or manipulated-looking stocks into surveillance tiers. Verified
example: NSE placed 19 securities under **ST-ASM Stage I effective 16 April 2026**.

| Tier | What it does to you |
|---|---|
| ST-ASM Stage I | Margin 50% (or existing if higher, capped at 100%) |
| ST-ASM Stage II | Margin **100%** |
| LT-ASM | Harsher. Non-F&O Stage I = 100% margin; Stages II–III cut the band a level; Stage IV = trade-for-trade |
| GSM I | 100% margin, **5% band** (no trade-for-trade yet) |
| GSM II | Trade-for-trade, 5% band, buyer deposits an extra **50%** of trade value (ASD) |
| GSM III / IV | Trade-for-trade, 5% band, **trades once a week**, 100% ASD; IV also bars any upward move |
| ESM I / II | Companies under ₹1,000 cr market cap. I = 100% margin, trade-for-trade, 5% band. II = 2% band and a **periodic call auction** every day. Minimum stay 90 days |

*Re-verified 2026-10-05 against NSE/SURV/59425 & 76363 (GSM), 69315 & 74008 (ESM, LT-ASM),
with a second independent check. Once-a-week trading is GSM III/IV, not ESM. The call
auction is ESM II, not GSM.*

You can enter a normal liquid stock on Monday and find on Friday that it only trades in a
weekly call auction. Your swing plan is void and there is no appeal.

**Rule:** check the ASM/GSM/ESM list before every entry, and re-check weekly on open
positions. The lists are free on NSE and BSE; Trendlyne mirrors them in one dashboard.

### 2.3 T2T (Trade-to-Trade) — compulsory delivery, no same-day exit

T2T stocks must settle by delivery; intraday is banned. Each trade settles gross, with no
netting. Stocks can move **into** T2T at any **fortnightly** review, but **out** only at
a **quarterly** one, and a stock leaving gets a 5% band until the next band review
(NSE/SURV/33844, 58561; second-checked 2026-10-05). Next quarterly review: circular
29 Oct 2026, effective 3 Nov 2026.

For a swing trader this is *survivable* (you're taking delivery anyway) but it removes
your ability to cut the same day if the thesis breaks at 10 AM. Treat T2T as a red flag
about the stock's quality, not just an inconvenience.

### 2.4 Settlement — T+1 default, T+0 optional for the top 500

India runs **T+1 as default** for every cash-segment security. The move was completed
on trade date **27 January 2023** (NSE Clearing). Since 11 Nov 2024, bought shares go
straight to your own demat account by 3:30 PM on T+1.

**T+0 is optional and barely used.** It covers the top 500 stocks (by market cap on
31 Dec 2024) plus 25 beta stocks, rolled out from 31 Jan 2025. It trades in a separate
"T0" series, 9:15 AM to 1:30 PM only, within ±1% of the normal (T+1) price. Brokers may
choose not to offer it: in Jul–Sep 2026 only 1–5 brokers' clients traded it each week
(NSE list, 28 Sep 2026).

Swing impact is small but real: money from a sale is free the next day (T+1), so plan
capital rotation around that. Don't count on T+0.

### 2.5 Auctions at the open and close — where a stop-loss order does nothing
*(Single check, 2026-10-05; SEBI circular 16 Jan 2026, NSE/CMTR/74969.)*
- **Closing auction for F&O stocks since 3 Aug 2026:** normal trading stops at 3:15 PM.
  A closing auction runs 3:15–3:35 PM, and the official close is set inside ±3% of the
  3:00–3:15 PM average. **Stop-loss orders are not accepted in the auction.** Non-F&O
  stocks still trade to 3:30 PM.
- **Pre-open from 7 Sep 2026:** 9:00–9:12 AM, with a random close on order entry.
  Stop-loss orders are not accepted, and pre-open trades can't be cancelled.
- So a gap at the open fills at the auction price, not at your stop. A close-based stop
  rule on an F&O stock is judged on the *auction* close.

---

## PART 3 — Delivery % : the single best India-only edge

**The US has no equivalent of this data.** NSE publishes, per stock per day, the
**deliverable quantity** and **delivery %** = shares actually moved into demat ÷ total
shares traded. It tells you whether a volume spike was real accumulation or intraday churn.

This directly fixes the weakest part of every generic breakout system:

| Breakout day | Volume | Delivery % | Read |
|---|---|---|---|
| A | 2× average | **70%** | Institutions took delivery. Real. |
| B | 2× average | **22%** | Intraday churn / operator activity. **Trap.** |

Both look identical on a price-and-volume chart. Only the delivery column separates them.

**Use it two ways:**
1. **Confirmation** — prefer delivery % > 50–60% on the breakout candle. It *should* weed
   out churn-driven breakouts, but how many it removes has not been measured here
   (ledger E10). Use it to rank set-ups, not as a hard veto, until it has been.
2. **Warning** — a stock in a strong run printing *falling* delivery % means the rally is
   trader-driven, not investor-driven. Expect a sharp reversal.

**Where to get it, free:**
- NSE → Reports → *Security-wise archives (Equities)* — per stock, per date.
- Daily **bhavcopy** CSV carries `DELIV_QTY` and `DELIV_PER` for every stock.
- Archives go back to 1994, free.
- Python: `pip install bhavcopy`, or `get-nse-daily`; getbhavcopy.com is a free GUI
  downloader that includes delivered quantity and percentage.
- Trendlyne shows per-stock delivery analysis without any coding.

> **Build note for Compound:** this is the highest-value data the app doesn't yet
> use. A daily bhavcopy pull gives delivery % for all ~2000 stocks in one CSV — enough to
> add a "Real Accumulation" badge to the screener.

---

## PART 4 — The real cost of a swing trade in India

First verified from Zerodha's charges page (2026-08-10). **Re-verified 2026-10-05**
against Zerodha's page plus the NSE, SEBI and Income-tax primary sources noted below.
Equity **delivery**:

| Component | Rate |
|---|---|
| Brokerage | **₹0** for individuals (HUFs, companies, trusts and firms pay 0.1% or ₹20 per order, whichever is lower) |
| STT | 0.1% **on buy AND sell** (0.2% round trip) |
| NSE transaction charge | 0.00307% |
| SEBI turnover fee | ₹10 / crore |
| Stamp duty | 0.015% on **buy** only |
| GST | 18% on (brokerage + SEBI + transaction) |
| **DP charge on sell** | **₹15.34 per scrip, per day** — flat, any quantity |
| STCG tax (held ≤12 months) | **20%**. Income-tax Act **2025 s.196** from 1 Apr 2026 (it was s.111A of the 1961 Act; 15% before 23 Jul 2024) |
| LTCG tax (held >12 months) | **12.5%** on gains above **₹1.25 lakh** a tax year. 2025 Act **s.198** (was s.112A) |

*Notes:* the NSE charge of 0.00307% has been ₹306.99 + ₹0.01 IPFT per crore since
1 Mar 2026 (NSE/FA/73061); `0.00297%` was only part of it, and Compound's sizer still
uses that figure. STT of 0.1% each side was unchanged by Finance Act 2026. DP ₹15.34 =
₹3.50 CDSL + ₹9.50 Zerodha + GST, per stock per sell day. A short-term loss can be set
off against any capital gain, a long-term loss only against long-term gains, carried
forward up to 8 years (2025 Act s.108). Two checkers agreed on the tax sections.

**Round-trip friction ≈ 0.22% of turnover + ₹15.34 + 20% of the gain.**

Two consequences most people miss:

1. **A "1:2 R:R" is really about 1:1.6 net.** On a ₹1.8 lakh trade making ₹19,760 gross:
   ~₹400 charges, ~₹3,870 STCG → **~₹15,490 net**. Plan targets on the net number.
2. **The DP charge is flat per scrip per sell day.** Scaling out over two days pays it
   **twice**. On a ₹20,000 position that's 0.15% — a real bite. On ₹2 lakh it's noise.
   **Rule: don't scale out across days on positions under ~₹50,000.**

---

## PART 5 — Setups that work here (and what the generic write-ups get wrong)

### 5.1 VCP done properly (Minervini)
Most Indian blogs reduce VCP to "a range breakout." It isn't. A true VCP is **2–4
progressively tighter contractions, each on lower volume** — e.g. −25%, then −15%, then
−8% — showing supply exhausting in stages before the breakout. Without the *tightening
sequence* you have a random consolidation. Add a tightness test to any breakout scan:
`(20-day high − 20-day low) < ~12% of price`.

### 5.2 Nifty200 Momentum 30 — a free, fully-published Indian momentum ranking
NSE's own strategy index. You can replicate the exact ranking rather than eyeballing
"relative strength":

- **Score** = 6-month **and** 12-month price return, each **divided by daily price
  volatility** (volatility-adjusted, so it favours smooth trends over spiky ones).
- Universe: Nifty 200. Modified free-float weighted, weight capped at 5%.
- **Rebalanced semi-annually, June and December.**

Use the score as a *selection ranking* (gate 3 of the stack), then take chart setups only
from the top-ranked names. This is O'Neil's RS Rating with published Indian maths.

### 5.3 Post-results consolidation breakout — India's best-timed setup
Don't hold through results; trade the *aftermath*. Let the gap happen, let the stock
consolidate 5–15 sessions on the new information, then take the breakout. You get the
re-rating without eating the gap.

**Results calendar (financial year Apr–Mar), SEBI deadline 45 days from quarter end
(60 for Q4):**

| Quarter | Reporting window |
|---|---|
| Q1 | July – August |
| Q2 | October – November |
| Q3 | January – February |
| Q4 | April – May |

**The order is looser than the folklore.** A count of NSE board-meeting dates for Nifty
500 companies over four quarters (Q2 FY26 to Q1 FY27) gave these medians, in days after
quarter end: **banks ~18–20**, **IT ~21–23**, NBFCs ~27–29, capital goods ~35–37,
**construction ~36–42**. Everything shifts later in Q4. "IT first within 15 days" holds
only for a handful of large IT names (TCS around day 9–12). Construction is reliably last.
*(One count on 2026-10-05; the second check was cut off by the usage limit.)* Use the
order as a rough guide to which sectors are event-free, and confirm each stock's own date.

### 5.4 Board-meeting intimation = your free earnings radar
For a results meeting, companies only have to notify NSE/BSE **at least 2 working days
ahead**, not counting the notice day or the meeting day (LODR Reg 29(1), since 17 May
2024; before that, 5 days). *The old "7–14 days" here was wrong; corrected 2026-10-05
after two independent checks.* So an intimation is a **short-notice** warning, not a
2-week calendar. Use Compound's results calendar (a Yahoo estimate, ≥4★ stocks only) for
the 5-session veto, and re-check the NSE intimations the day before entry. Results must
reach the exchange within 30 minutes of the board meeting ending (Reg 30).
**Rule: no new swing entry within 5 sessions of results, whether declared or estimated.**

### 5.5 FII / DII daily cash flows — regime confirmation, not a timing signal
NSE publishes provisional FII and DII cash-segment activity **after 5:30 PM every trading
day**. Sustained FII net selling in cash = broad pressure regardless of how good your
chart looks; DII absorbing on dips = the floor is being defended. Use it to size down,
never as an entry trigger.

### 5.6 Promoter pledge — a hard veto
SEBI requires promoters to disclose *reasons* for encumbrance once it reaches **20% of
total share capital or 50% of their own holding** (confirmed 2026-10-05). *Encumbrance* is
wider than pledge: it includes non-disposal undertakings and negative liens (SAST Reg
28(3)). The figure shows in the quarterly shareholding pattern, due within 21 days of
quarter end (LODR Reg 31). NSE also raises margins when pledge is high: market cap above
₹1,000 cr with pledge above 25% → at least 35% margin (NSE/SURV/74008; single check).
*The old "~300 companies / ~60 above 99%" figures could not be traced to any primary
source and were removed.* Pledge invocation forces open-market selling, which is exactly
what produces multi-day lower circuits.
**Pledge >20% of capital = don't swing trade it, whatever the chart says.**

### 5.7 Expiry-day distortion (matters even if you never touch F&O)
Since **1 September 2025**: NSE weekly expiry is **Tuesday**, BSE Sensex weekly expiry is
**Thursday**; NSE monthly is the **last Tuesday**. Stocks in the F&O list get pushed around
by unwinding on those days. **Don't judge a breakout candle printed on an expiry day** —
wait for the next session's confirmation.

---

## PART 6 — What the evidence does NOT support

Being honest about this is worth more than another setup.

**Seasonality is mostly noise.** NSE's own research paper and peer-reviewed studies find
**limited evidence** of monthly seasonality in Indian equities. The two findings that do
survive: December is genuinely strong (Nifty 50 averaging ~+3.10% since 2002), and
**January shows a statistically significant *negative* return** for both Nifty 50 and Bank
Nifty. Most months show no significant variation. **Do not build a system on the calendar.**

**Momentum works — the drawdowns are what kill you.** Academic work confirms momentum is
robust in India (winners beat losers in the medium term, 2000–2013 sample). But backtests
show pure momentum around **14% CAGR with a −70% maximum drawdown**; adding an
anti-speculation turnover filter improved it to ~**18% CAGR with −62% DD**. Those
drawdowns end careers. That is the case for the market gate. But whether the gate
actually shrinks those drawdowns has **not** been measured. What has been measured is
Compound's 19-year index test (ledger E1): red markets are not worse on average, but
their bad outcomes are ~25% deeper. So treat the gate as risk control, not a forecast.

**Treat blog backtests as unverified.** Claims like "40% CAGR" circulate from Medium posts
with no published methodology, out-of-sample test, or cost assumptions. Journal papers and
NSE's own index factsheets are the tier to trust.

---

## PART 7 — Why cash over F&O is correct (SEBI's own numbers)

The one claim in every "cash beats F&O" article that is fully supported:

- **FY25: ~91% of individual F&O traders lost money.** Net losses **₹1.05 lakh crore**, up
  **41% year-on-year**.
- **FY22–FY24: 93% lost**, aggregate losses over **₹1.8 lakh crore**.
- The worst 3.5% (~4 lakh traders) averaged **₹28 lakh loss each** over three years,
  including costs.
- Unique individual F&O traders fell from **61.4 lakh (Q1 FY25) to 42.7 lakh (Q4 FY25)**
  after SEBI's October 2024 curbs.

Cash equity has no theta decay, no expiry, no margin call, and no forced square-off. The
cost of that safety is that circuit filters and gap risk are now *your* problem — which is
what Parts 2 and 3 of this file exist to manage.

---

## Sources (primary where possible)

- SEBI — F&O individual trader loss studies (Sept 2024 press release; FY25 update)
- NSE — Security-wise archives (equities) / bhavcopy delivery data; circuit breaker
  and price-band documentation; ST-ASM circulars (April 2026)
- SEBI — Master Circular for Stock Exchanges, Dec 2024, Ch. 1 Trading (paras 2.3 price
  bands, 2.5 dynamic bands for F&O stocks); CIR/MRD/DP/04/2014 (bands on index-only
  constituents); NSE "Price Bands" page. Verified 2026-10-05 (evidence ledger E11)
- NSE research paper — *Stock Market Seasonality: A Study of the Indian Stock Market*
- niftyindices.com — Nifty200 Momentum 30 methodology whitepaper
- Zerodha — charges page (equity delivery), ASM support documentation
- Peer-reviewed: momentum effect in Indian markets (Garg & Varshney 2015; ScienceDirect
  portfolio-based momentum study); month-of-the-year effect studies
- Trendlyne — ASM/GSM dashboards, per-stock delivery analysis
