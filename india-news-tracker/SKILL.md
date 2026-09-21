---
name: india-news-tracker
description: Use when the user asks for Indian stock market news or headlines — "market news today", "what happened in the market", a daily or evening briefing, news on Compound's picks, or news about a specific NSE/BSE stock or sector.
---

# India News Tracker

## Overview

Indian market news on this PC comes from one working system: the **market-news** repo at
`C:\Users\MIS Lakshman\market-news`, run by the Windows task "Market News" daily at 18:00
IST. This skill fetches nothing itself. It says where that system's output is and how to
report it with its timestamp.

## Where the news is

| Question | Read | What is in it |
|---|---|---|
| Market news, daily briefing | `C:\Users\MIS Lakshman\market-news\latest.md` | Line 3 is `*Generated YYYY-MM-DD HH:MM IST*`. Headlines from 5 RSS feeds (Economic Times, Livemint, Business Standard, Yahoo Finance, CNBC), each with its publish time, plus prices and per-ticker news for a short watchlist |
| News on Compound's picks | `C:\Users\MIS Lakshman\market-tracker\news.json` | `generated`, then `news` keyed by Yahoo symbol (`CASTROLIND.NS`) → list of `title` / `link` / `publisher`. It carries **no article dates** — say so when quoting it |
| One stock or sector | Search both files above for the name and the symbol | Not there → web search, giving every article's date |
| Why today's report is missing | Last 20 lines of `C:\Users\MIS Lakshman\market-news\task-run.log` | A good run ends `[exit code 0]`. A run that died shows a traceback and no exit line |

## Recipe

1. Read the Generated line of `latest.md`. Put that time in the answer.
2. If it is older than the most recent 18:00, check `task-run.log` for the reason, then refresh:
   ```bash
   PYTHONIOENCODING=utf-8 "/c/Python314/python.exe" "/c/Users/MIS Lakshman/market-news/news_report.py"
   ```
   Success is the output ending with `saved ...market-news-YYYYMMDD.md` and
   `Picks news N/20`. The same run rewrites `latest.md`, `latest.json`, Compound's
   `news.json` and adds a `feed-health.log` line — all expected. The absolute python path
   matters: bare `python` resolves to a Store stub on this machine.
3. Answer as a headline list: headline, source, publish time, link. Price moves come from
   the report's price lines; impact and sentiment are not in the report, so the answer has none.

## Not tracked here

- **BSE/NSE filings, SEBI or RBI circulars, bulk/block deals, results calendars,
  dividends/splits, broker (Groww/Zerodha) prices.** Nothing collects them. When asked,
  say they are not tracked and offer a web search with dated results.
- **`scripts/news_fetcher.py` in this folder is not part of this skill.** Its `--days`
  filter is computed and never applied, so on 2026-09-14 it returned a MoneyControl story
  dated 23 Apr 2024 as "last 3 days". `references/` and `assets/` belong to the same
  never-built upstream design.
- Cash equity only — no F&O framing.
