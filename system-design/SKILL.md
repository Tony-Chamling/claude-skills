---
name: system-design
description: Decide how a system should be built, explain why it breaks, and teach how the underlying technology actually works — architecture-level, before or instead of writing code. Use whenever the user asks whether something will scale, why an app or sheet got slow, where data should live (Sheet vs SQLite vs Supabase vs IndexedDB vs a file), whether something needs a queue / cache / index / real database, what happens when more people or more rows arrive, how to structure an app before building it, why two people editing at once made an edit vanish, or how something works under the hood — databases and indexes, git, web servers, search and TF-IDF, interpreters and parsers, neural networks, containers. Also covers agent and automation architecture: durable state, token budget ceilings, and when to systematize before delegating. Trigger on "will this scale", "why is this slow", "is this the right way to build it", "what breaks when", "should I use X or Y for storage", "how does X actually work", "explain X to me", "teach me how X works", "we're hitting a limit", "it times out", "it worked with 10 rows not 5000", "someone's edit disappeared", and on any capacity, quota, or concurrency question about Google Sheets, Apps Script, SQLite, Supabase, GitHub Pages or browser storage. Use before app-forge builds anything with more than one user, more than one writer, or more than a few thousand rows. This skill DECIDES, EXPLAINS and TEACHES; app-forge BUILDS — when both apply, run this one first and hand it the verdict.
---

# System Design (at your actual scale)

## The one idea that makes this skill worth its context

**Almost all system design writing is aimed at a scale you will never hit.** The
canonical source for this skill — `system-design-primer` — teaches you to design
Twitter's timeline for 150 million users. Tony's systems serve 5 to 50 people in
one office in India.

That does not make the principles useless. It makes them **mis-priced**. The same
concept costs a different amount at a different tier:

- At Twitter's scale, "add a cache" is a week of work and obviously worth it.
- At the VKSG checklist scale, "add a cache" is a week of work and buys nothing,
  because the whole dataset fits in memory and the real bottleneck is a 6-minute
  Apps Script execution limit.

So the job here is never "apply the pattern." It is **establish the tier, then
apply only the patterns that earn their place at that tier.** A recommendation
that would be correct at Google and is wrong here is still wrong.

The governing rule: **do the cheapest thing that survives 10x.** Not 1000x. If
the system serves 20 people today, it must not fall over at 200. It does not need
to handle 20,000 — by then the business has changed and so should the system.

---

## Step 0 — For an existing app, read its own guards first

Before producing a single finding about an app that already runs, read, in this
order: **its `HANDOFF.md` "settled decisions", its own health-check script, and
what the UI already displays.**

This is not diligence for its own sake — it is the difference between advice and
noise. A generic system-design pass produces generic findings, and a mature app
has usually already solved them, often better than you would have. Reporting them
anyway costs the user their trust in everything else you say, because they now
have to check each of your claims against work they already did.

The concrete failure this rule exists to prevent is recorded in `issues-log.md`
(2026-08-14): three findings delivered on STOCK Mining, two and a half of which
were already handled — one was a *settled decision explicitly marked "do not
re-litigate"*, one was already implemented in the app's own health check in a
better form, and one was already visible in the UI. The single finding that
survived was the one no existing guard covered.

Signals that an app has already thought about this, and that your generic
findings will be wrong:

- a `HANDOFF.md` with a "settled decisions" section — read it, and treat entries
  there as closed unless new evidence contradicts them
- a health-check or audit script — read what it checks; that list *is* the list of
  problems already taken seriously
- comments in the code explaining why something counter-intuitive is that way —
  those are usually scar tissue from a real incident

**Then look for what none of those cover.** That gap is where the genuine finding
lives, and it's the only part worth the user's attention.

## Step 1 — Establish the tier

Never answer an architecture question without knowing which of these you are in.
If the user hasn't said, infer it from the app and state your inference in one
line so they can correct it.

| Tier | What it is | Typical here | The wall you hit |
|---|---|---|---|
| **T0** | One person, one machine, no network | Python Xtract tools, single-file HTML apps (PDFier, Prism, HR Letters) | Browser RAM, file size, one user at a time |
| **T1** | Small team on Google's rails | Master Checklist, Daily Accounting, Compliance, Delegation, App Hub | Apps Script quotas + Sheets cell ceiling + **concurrent edits** |
| **T2** | Real app, real database | FEEL Store (Node/SQLite), anything Supabase-backed | Single-writer contention, backups, hosting uptime |
| **T3** | Public internet traffic | VKSG website + job portal | Almost nothing — static files are effectively free; only the dynamic parts matter |

Two things follow immediately from the tier:

- **T0 and T3 rarely have real scaling problems.** If someone reports one, the
  cause is usually a specific bug (an O(n²) loop, an unbounded array, a
  full-resolution image), not architecture. Go find the bug; don't redesign.
- **T1 is where the genuine limits live**, and they are quota limits, not
  performance limits. The system doesn't get slow — it gets *cut off*. Read
  `reference/stack-ceilings.md` for the exact numbers before answering any T1
  capacity question. Guessing at Apps Script quotas has burned this user before.

---

## Step 2 — Five questions, in this order

Ask these of any system before recommending anything. They're ordered so that the
cheapest-to-answer questions eliminate the most options.

1. **How many rows, and how fast does that grow?**
   50 rows/month and 50,000 rows/month are different systems. Get a number, even
   a rough one. Most "will it scale" questions dissolve here — if the answer is
   "we'll have 4,000 rows in three years," the answer is "anything works, build
   the simple one."

2. **How many people write at the same time?**
   Readers are cheap and almost never the problem. *Concurrent writers* are the
   problem, and they are the single most under-appreciated failure mode at T1.
   One writer: relax. Two or more hitting the same row: see the lost-update trap
   below.

3. **What happens if this data is wrong or gone tomorrow?**
   This sets how much you spend on backups and validation, and nothing else
   should set it. A birthday-letter generator and a statutory compliance register
   deserve different answers.

4. **Does anyone wait while it runs?**
   If a human is staring at a spinner, the budget is ~2 seconds and you optimise
   for latency. If it's a nightly trigger, the budget is minutes and you optimise
   for not-hitting-quota. These pull in opposite directions — know which you're in.

5. **Who maintains it in six months?**
   Here that answer is "Tony, directing an AI." That is a real constraint and it
   should bias every choice toward **fewer moving parts**, even at some cost in
   elegance. A clever three-service architecture that nobody can debug is worse
   than a plain one that's slightly slower.

---

## Step 3 — The pattern ladder

When something is wrong, climb from the cheapest fix upward. Stop at the first
rung that solves it. The overwhelming majority of real problems at T0–T2 are
solved on rungs 1–3, and reaching for rung 5 first is the classic failure of
system-design advice applied at small scale.

### "It's slow"

1. **Measure where the time actually goes.** Not optional and not a formality —
   intuitions about slowness are wrong more often than they're right. Half the
   time it's one unexpected call in a loop.
2. **Stop doing the work repeatedly.** Move the call out of the loop. Read the
   whole Sheet range once instead of cell-by-cell (this alone is often a 50x win
   in Apps Script — each `getValue()` is a separate round trip).
3. **Only fetch what you need.** Query the 200 rows for this month, not all 40,000.
4. **Add an index** (real database) or a lookup object keyed by ID (in-memory).
   Turns a scan into a jump.
5. **Cache** — and only now. Caching is the first rung that adds a permanent new
   category of bug (stale data), so it must buy something real.

### "It breaks when two people use it"

This is the T1 killer and it deserves its own ladder because the instinct — "add
more capacity" — fixes nothing.

1. **Understand the lost update.** Two people open the checklist. Both read row
   40. A ticks it, B adds a note. B writes last; A's tick vanishes. Nobody sees
   an error. This is not a bug in the code — it is the read-modify-write race,
   and it is invisible until someone notices their work disappeared.
2. **Write narrowly.** Update the single cell that changed, never rewrite the
   whole row or the whole sheet. Most lost-update pain at T1 comes from
   over-broad writes clobbering neighbours.
3. **Lock** (`LockService` in Apps Script). Serialises the dangerous section.
   Cheap, and the correct answer surprisingly often.
4. **Append instead of edit.** Write an event log — "user X ticked task 40 at
   time T" — and compute current state from it. Concurrent appends don't collide.
   This is the pattern behind every audit log and it also gives you history free.
5. **Move to a database with real transactions** (T2). Correct, and the most
   expensive. Justify it before recommending it.

### "It hits a limit / times out"

1. **Check the actual quota number** in `reference/stack-ceilings.md`. Don't
   theorise about which limit was hit — they have very different fixes.
2. **Batch.** One `setValues()` on a 500-row range beats 500 single writes by
   orders of magnitude, and burns a fraction of the runtime.
3. **Chunk across runs.** Process 200 rows, save a cursor, let the next trigger
   continue. This is how you beat a 6-minute execution ceiling without changing
   platforms.
4. **Move the heavy part off the constrained platform.** OCR, image work, and
   anything CPU-bound do not belong in Apps Script.
5. **Change tier.** Real, but it's a project — not a fix.

### "Data got lost or corrupted"

1. **Find out whether it was overwritten or never written.** Different causes,
   different fixes; guessing wastes a day.
2. **Add an append-only audit log** — timestamp, who, what, old value, new value.
   Makes the next incident diagnosable instead of mysterious.
3. **Validate at the edge**, when data arrives, not when it's read.
4. **Automate a backup** with a retention window, and confirm a restore actually
   works. An untested backup is a rumour.

---

## Step 4 — Where should this data live?

The most common decision, so here it is directly. Match the *first* row that fits.

| If… | Put it in | Why not the next one up |
|---|---|---|
| One user, never leaves the machine | A JSON or CSV file next to the app | A database is pure overhead for one reader |
| One user, in a browser, small | `localStorage` (**5 MiB/origin**) | Nothing to install, works offline |
| One user, in a browser, with images/files | **IndexedDB** (gigabytes) | `localStorage` dies around the 50th saved photo — base64 inflates binary ~33% |
| A team needs to *see and edit* it | Google Sheet | They already know it; the UI is free; that is worth a lot |
| A team needs it but must not hand-edit it | Sheet with a form/app in front, or SQLite | Direct editing is exactly how the data gets corrupted |
| Relationships, transactions, or >100k rows | SQLite (single server) → Postgres/Supabase (multi-user) | Sheets has no transactions and no referential integrity |
| Multiple people writing the same records concurrently | A real database, full stop | This is the one case where T1 genuinely cannot be patched |

**The Sheets rule of thumb:** a Google Sheet is an excellent database right up
until two people write to the same row at the same time, and a poor one from that
moment onward. Tier the decision on *concurrent writers*, not on row count —
row count is almost never what kills a sheet-backed system here.

---

## How to deliver the answer

This user is a technical director who reasons in systems and directs an AI to
write the code. He does not want a survey of options, and syntax is not the
deliverable — the *decision* is.

- **Lead with the verdict.** "Keep it in the Sheet" / "This needs SQLite now."
- **One line of why**, in consequences, not vocabulary. "Two people tick tasks at
  the same time, so a sheet will silently drop one of them" beats "insufficient
  ACID guarantees."
- **Say what breaks if the call is wrong**, and roughly when. "This is fine to
  about 5,000 rows; past that the daily trigger starts timing out."
- **Give the number when a number exists.** Quotas and ceilings are facts —
  look them up in `reference/stack-ceilings.md` rather than estimating.
- **Never present a menu of libraries.** Pick one, one line on why.
- Reach for an analogy only when it earns its place. A queue is a ticket counter;
  an index is a book's index; a cache is keeping the file on your desk instead of
  walking to the cabinet. One is plenty — stacking them is condescending.

If the honest answer is "what you have is fine, don't change it," **say that**.
Recommending an upgrade nobody needs is the most expensive failure mode of this
entire subject, and it is the default failure mode of anyone who has just read a
system design book.

---

## Reference files

Read the one you need; don't load all three.

- **`reference/primer-core.md`** — the distilled `system-design-primer`: latency
  numbers, CAP, consistency and availability patterns, caching strategies, queues,
  load balancing, SQL vs NoSQL, sharding. Each with an *at-your-scale verdict*
  so a T3 pattern doesn't get quoted at a T1 problem. Read when the question is
  conceptual or when you need the canonical definition of something.

- **`reference/stack-ceilings.md`** — hard numbers and known failure modes for
  Apps Script, Google Sheets, SQLite, Supabase, static hosting and the browser.
  Read before answering any capacity, quota, or "will it hold" question. Contains
  the verified figures; do not answer these from memory.

- **`reference/under-the-hood.md`** — curated pointers from `build-your-own-x`
  and `project-based-learning`, organised by mechanism rather than by language.
  Read when the question is "how does this actually work" — how an index makes a
  lookup fast, how git stores a commit, how a server handles two requests at once.
  Every link verified live on 2026-08-14. This file exists because the quality of
  direction is capped by the quality of the mental model: knowing what an index
  physically *is* turns "make it faster" into "index that column."

- **`reference/agent-architecture.md`** — system design applied to agent systems,
  drawn from the `self-improving` topic (306 repos): durable state, budget
  ceilings with graceful degradation, and the systematize-before-delegate loop.
  Read when the question is about how an agent, skill, or automation should be
  structured — or when designing anything that hands work to a subagent.

## Keeping this skill honest

`issues-log.md` in this folder records cases where this skill's advice turned out
wrong, or where a real number moved (quotas change without notice). When a
recommendation from here fails in the field, append the case and correct the
relevant reference file in the same pass — a stale ceiling is worse than no
ceiling, because it gets trusted.
