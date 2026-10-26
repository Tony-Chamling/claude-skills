# Flows — selling, portfolio, the trade plan, ETFs and gold, the qualify list

SKILL.md covers "is X a buy?". This file covers everything else people actually ask.
Every flow starts with **dated data**: `python compound_ops.py check SYM --pot <pot>`,
run from `C:\Users\MIS Lakshman\market-tracker`, or fetched candles with their date.
Never use a price from memory.

---

## A. "Should I sell X?" / reviewing a holding

**First, find the entry logic** (trend or value). It's in the trade plan or the issues
log. If neither exists, ask. The logic decides which list below applies, and it never
switches mid-trade (gate 6).

### Trend trade — check these in order; the first one that fires decides
1. **Stop hit** (price at or below the stop set at entry) → sell. Don't wait for a
   bounce. If the stock is locked at a lower circuit, sell at the first open. GTT only
   *triggers* a limit order; it doesn't guarantee a fill.
2. **Stage 4** (price below a falling 30-week / 150-day MA) → sell everything (Weinstein).
   **Stage 3** (the MA flattening, price chopping around it on heavy volume) is where the
   top forms, so act before Stage 4. **Swing / short-term trade → exit.** **Long-term
   holding → take part profit and tighten the stop** to just under the latest swing low,
   then sell the rest at Stage 4. (Weinstein's trader vs investor split; matches SKILL.md
   gate 7 and the horizon playbooks.)
3. **Failed rally** (a bounce after a dip that fails to make a higher high) → sell into
   it (Livermore: "never try to sell at the top").
4. **The reason is gone.** The one-sentence reason recorded at entry no longer holds →
   the trade is over.
5. **Results within 5 sessions without a cushion** (less than about one stop-distance in
   profit) → cut or exit first. A results gap jumps the stop.
6. **The rules changed mid-trade:** moved into ASM/GSM/ESM/T2T, or the band cut to 2/5%
   → exit while exits are still on your terms.
7. **Promoter pledge invoked**, or promoters selling into strength → exit.

None fired → **hold and trail the stop** (Darvas). Raise it under each new higher swing
low; never lower it. **Being up is not a sell trigger; Stage 3 is** (handled as in step 2,
by horizon). For a swing, also take part of the profit into the next resistance.

### Value buy — a different exit
Re-check the value case: earnings, debt, what you pay against what it's worth (Graham).
A price fall alone is not a sell signal; a broken thesis is. **Never** rename a losing
trend trade as a "value holding".

### Never
Average down a trend trade · add to a loser (pyramid only into profit) · move a stop down.

*Evidence:* Compound's exits (stop the same day, three Avoids in a row, 90-day horizon)
saved money compared with holding on: −5.02% as sold vs −6.89% held (ledger E3,
re-check 2026-10-23).

---

## B. "Review my portfolio"

Say which book you're reading. They're different things.

- **Compound's paper book:** `python risk_check.py` (in market-tracker). It shows
  reserve, capacity and troubled positions first. It reads Compound's own calls, **not**
  the user's holdings.
- **The user's real holdings:** ask for symbol, quantity, average price, the **cash** they
  hold, and each holding's stop if they have one. Run `check` on each holding for today's
  dated price. Then, with these definitions fixed so the answer can't flip:
  - **Value at market**, never at cost: value = qty × today's price from `check` (show
    cost alongside for reference). **Pot = cash + Σ value at market.** If the user gives
    only a "pot", say you're treating it as total capital today, so cash = pot − Σ value.
  - **Which stop:** the stop the user is actually honouring (their trade plan, trailed
    up). If they have none, use Compound's stop from `check` as a placeholder for the risk
    sum, label it as that, and make **"no stop recorded"** the first fix.
  - **Open risk:** Σ qty × (price − stop), counting only holdings still above their stop.
    Total ≤ **6%** of the pot.
  - **Position size:** each value ≤ **20%** of the pot. **Cash ≥ 25%** of the pot.
  - **Concentration:** several holdings in one sector → flag it. Their stops tend to
    fire together. (This is judgement; there's no measured threshold.)
  - **Order by trouble first** (nearest to its stop, Stage 3/4, a veto now failing),
    never by return.
  - Then run section A on anything flagged.

---

## C. The trade-plan card (fill it BEFORE entry)

```
TRADE PLAN  <SYM>   <date>   market gate at entry: green | red
Logic     : trend | value          (the exit follows the logic)
Horizon   : swing | short | long
Reason    : <one sentence. When it is gone, the trade is over>
Entry     : <price>   (data dated <date>, source <check | candles>)
Stop      : <price> = <x>% below   (<swing low | 2xATR>; pattern fails at <floor>)
Size      : <shares> at 1% of pot <pot> = Rs <risk>; position <y>% of pot (max 20%)
Target    : <price>; net R:R <n>:1 after costs + 20% STCG (want >= 2:1 net)
Veto      : band <> · surveillance <> · results in <n> days · pledge <> · turnover <>
Exit if   : stop · Stage 4 · Stage 3 (trade: exit; long-term: part + tighter stop) · failed rally ·
            reason gone · results <5 sessions · ASM/GSM/ESM/T2T · pledge invoked
```

**Net R:R, quickly:** net reward ≈ gross gain × 0.8 (20% STCG), minus ~0.25% of the trade
value in costs. Net risk ≈ gross loss plus ~0.25%. Compound's Size-it panel itemises the
charges. Its NSE rate (0.00297%) is a little out of date; the rate today is 0.00307%
(india-edge Part 4), a difference of about ₹1 per lakh.

**P/L % in the log is GROSS:** (exit − entry) ÷ entry. Write the net figure (after costs
and tax) beside it when it's known, labelled "net".

**On close**, the card becomes one `issues-log.md` row: date · stock · logic · gate ·
entry → exit · P/L % · rule followed/broken · lesson. Log it before discussing anything
else.

---

## D. ETFs, gold and other "should I buy" assets

*Figures verified 2026-10-05 against primary sources (CBIC, Income-tax Act 2025, RBI,
SEBI, BIS, the fund house). One checker, so where this file says unverified, don't quote
a number.*

**First, for any gold question, ask what it's for:** a gift or festival, a long-term
hedge, or a trade. The answer decides which of the paths below applies.

**ETFs (gold, Nifty, sector) are NSE cash instruments, so the same stack applies**, on
the **weekly** chart. Stage 2 means above a rising 30-week MA, and a trend entry still
needs gate 1 green. Compound rates an ETF only if it's on `watchlist.txt`, so get dated
weekly candles with this command (tested 2026-10-05; it drops the unfinished current
week, which otherwise prints `nan`):

```
python -c "import yfinance as y; c=y.Ticker('GOLDBEES.NS').history(period='2y',interval='1wk')['Close'].dropna(); m=c.rolling(30).mean(); print('week of', c.index[-1].date(), '| close', round(float(c.iloc[-1]),2), '| 30w MA', round(float(m.iloc[-1]),2), '| 30w MA 4 wks ago', round(float(m.iloc[-5]),2), '| rising' if m.iloc[-1] > m.iloc[-5] else '| falling')"
```

Swap the ticker as needed (NIFTYBEES.NS, BANKBEES.NS). Close above a **rising** 30-week
MA = Stage 2. Cost = a normal share trade plus the fund's yearly expense ratio (Nippon
India ETF Gold BeES: **0.81%** total on 30 Sep 2026).

**Physical gold, digital gold and SGBs: costs and tax decide first.** A coin can't use a
stop-loss.

| | Getting in and out | Tax on a sale from 1 Apr 2026 (Income-tax Act 2025) |
|---|---|---|
| Coins / bars | **3% GST** on value (CBIC N.9/2025-IT(Rate), from 22 Sep 2025), plus the seller's premium. The GST isn't recovered when you sell, and buy-back deductions vary | Long-term after **24 months**: **12.5%**, no indexation (s.197, s.2(101)(a)); shorter → slab rate |
| Gold ETF | Normal share-trade costs + expense ratio | Long-term after **12 months**: **12.5%** (s.197); shorter → slab rate |
| SGB | **No new issues since 2023-24 Series IV** (Feb 2024, RBI). Older SGBs trade on NSE | Sold on the exchange: long-term after 12 months, 12.5%. **Held to maturity: tax-free ONLY if you held it from original issue** (s.70(1)(x), substituted by Finance Act 2026). An SGB bought on the exchange and held to maturity is **not** exempt |
| Digital gold (apps) | — | "Entirely outside the purview of SEBI": no investor protection (SEBI PR 70/2025, 8 Nov 2025). **Avoid** |

- **Hallmarking:** mandatory BIS hallmarking (HUID) covers jewellery and artefacts and
  **excludes coins and bullion** (BIS Hallmarking Order 2020, cl. 2(3)(g)). So "BIS
  hallmarked" is not a guarantee for coins. Ask for the refiner's brand and assay
  details, and get the jeweller's buy-back terms in writing.
- **Unverified, so don't quote a rate:** GST on making charges in a jeweller's retail
  sale (the only 5% entry found is job-work on gold the customer supplies) · a gold-ETF
  expense range beyond Gold BeES · premature SGB redemption after 5 years.
- **Hedge vs trade** (gate 6: entry logic = exit logic). As a **hedge**: a small slice
  decided in advance, bought in instalments, no stop, kept apart from trading money
  (two-account rule). As a **trade**: the ETF only, weekly Stage 2, a normal stop and 1%
  risk. Never let a losing gold *trade* turn into a "hedge".
- **Gift or festival coins** are not an investment decision. Keep the amount small;
  timing barely matters.

---

## E. Out of scope — say so plainly

F&O, options, futures, intraday leverage, MTF and crypto are not part of this playbook.
For F&O, cite the SEBI loss studies (india-edge Part 7) and offer the cash-equity
version of the idea instead. Mutual funds and SIPs are outside it too: they have no
stack or stop. Say so, and apply only the universal parts (costs, sleeping-point sizing,
believability weighting).

---

## F. "Which stocks qualify right now?"

Run `python compound_ops.py ready [--top N]` (from `market-tracker`). It lists every stock
with no gate-0 FAIL in Stage 2, in Compound's rank order, using the **same** veto as
`check` (oracle RD10; a tester rebuilt it from raw fields and got the identical 252 names).
It flags: **UNMEASURED band/GSM/fill/turnover** (not a pass, so check by hand) · a stop
beyond the 8% line · results in 8–10 days (count the sessions) or no date (check NSE) ·
box state · expanding volume. **On any day the gate isn't green, the report is titled
"WATCHLIST ONLY - NOT BUYABLE TODAY" and the answer is "none qualify today"**: present it
as names to watch, never as buys. Only a green gate earns the "READY LIST" title. For any name the user picks, run `check SYM --pot <pot>` before discussing an entry.
Every name still owes ASM/ESM/T2T and pledge checks by hand.
