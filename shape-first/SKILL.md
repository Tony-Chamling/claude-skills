---
name: shape-first
description: >-
  Decide whether a thing is worth building, how much time it is worth, and when to
  stop — before app-forge writes a line. Distilled from Shape Up (Ryan Singer,
  37signals) and The Grug Brained Developer (Carson Gross), re-priced from
  Basecamp's six-week team cycles down to one person directing an AI at office
  scale. Use when an app or feature idea arrives ("build me a tool that…", "I had
  an idea"), when a build has run long or keeps growing, when deciding whether to
  add to an app that already works, when something already built is going unused,
  or before betting a weekend on anything. Produces a five-part BET — Problem,
  Appetite, Solution, Rabbit holes, No-gos — that app-forge builds against and the
  tester agent tests against. Trigger on "is this worth building", "how long should
  this take", "should I add", "it's taking too long", "it keeps growing", "nobody's
  using it", "what should I build next", "scope". Do NOT use for HOW to build it
  (app-forge), whether it will scale (system-design), or why it's broken
  (deep-solve).
---

# Shape First

Decide **if** and **how big**, before anything gets built. This skill runs ahead of
`app-forge` and hands it a bet; it does not build, and it does not take the brief —
app-forge phase 1 already does that.

> **Scope and limits.** Distilled from two sources, both legitimately held: Shape Up
> (free full text + official PDF, 37signals) and grugbrain.dev (freely published).
> Shape Up assumes three people, six-week cycles, and paying customers. You are one
> person directing an AI, shipping to 5–50 people in one office, where a build is
> hours. **Every mechanic below has been re-priced for that.** Applying the book
> straight here would be wrong — the same mistake `system-design` exists to prevent
> when it refuses to hand you Twitter's architecture.

---

## The one idea

**An estimate starts from the design and produces a time. An appetite starts from
the time and produces the design.**

That inversion is the whole skill. "How long will this take?" invites the answer
"as long as it takes", and every app you have ever watched sprawl sprawled through
that door. "This is worth one evening — what fits?" forces a design decision on the
very first move, while it is still free to make.

An appetite with no stopping rule is a wish. What makes it real is the **circuit
breaker**: when the time is up, the project ships or it dies. The clock does not
extend. The scope bends.

---

## The five gates

They run in order. Any gate can kill the idea, and killing it at gate 2 is a win —
that is the cheapest the idea will ever be to stop. Their output is the bet, so the
process and the artifact are the same five things.

### Gate 1 — Problem
**A single specific story showing why the status quo does not work.** Not "we need
a better X". A named person, a real occasion, what went wrong.

Inside this gate sits the test that matters most here:

> **Baseline — what are people doing right now without this thing?**

If the honest answer is "coping fine", stop. This is the gate the Daily Accounting
Checklist would have failed: it was built, deployed, and used **zero times in 17
days**, because the baseline was already good enough for the people it was aimed at.
Nothing downstream — not a better UI, not more features — recovers from a missing
problem.

**Fails when:** you cannot name a person and an occasion; or only you wanted it.

### Gate 2 — Appetite
**Pick the time box before the solution.** Not a prediction — a decision about what
this is worth. At your scale:

| Appetite | Means |
|---|---|
| **One sitting** | 2–3 hours. One HTML file, one job, no storage decisions. |
| **One evening** | The default. Most useful tools you have built are this size. |
| **One weekend** | Real scope. Multiple screens or a real data model. |
| **Two weekends** | The ceiling. Past this, it is not one project — go back to gate 1 and cut it into two. |

Singer's rule for choosing a cycle length: long enough to finish something
meaningful, short enough that you **feel the deadline from the beginning**. Six
weeks is that length for a team of three writing code by hand. With an AI writing
the code, a weekend is.

**Fails when:** you estimated instead of deciding; or you picked "two weekends" to
avoid cutting anything.

### Gate 3 — Solution, shaped
Shaped means **coarse on purpose** — concrete enough to bet on, loose enough that I
still have room to make engineering calls. Two tools, both deliberately low fidelity:

- **Breadboard** — the screens, the things you can click on each, and what connects
  to what. No layout, no styling. Tests whether the flow works.
- **Fat marker sketch** — a drawing so thick you *cannot* add detail. Tests whether
  the shape works without inviting an argument about pixels.

The failure on either side is real: too vague and you have handed me a wish; too
precise and you have written a spec, which spends your judgement on decisions that
are mine and leaves none for the ones that are yours.

**Fails when:** it is a wish ("make invoicing better") or a spec (field-by-field).

### Gate 4 — Rabbit holes
**Name the part that could swallow the whole appetite** — the thing nobody has
solved yet. Then either solve it now, on paper, or declare it out of bounds.

An unnamed rabbit hole is the single most common reason an evening's build eats a
week. Singer's term for finding them before betting is **de-risking**, and it is
cheap: it happens in a sentence, before anything is built.

**Fails when:** every part feels equally known. Something is always the risky part;
if you cannot see it, you have not looked.

### Gate 5 — No-gos
**Write down what this deliberately will not do.** Functionality and use cases
excluded on purpose, to fit the appetite.

This is the highest-leverage line in the whole bet and the one always skipped. It
does three jobs at once: it makes the appetite achievable, it kills the "while we're
in there…" conversation before it starts, and — see below — it tells the tester what
*not* to report as missing.

**Fails when:** the list is empty. An empty no-go list means the scope is still
unbounded, whatever the appetite says.

---

## The bet

The five gates produce one artifact. Write it before saying go — it is six lines,
not a document:

```
PROBLEM   : <the specific story, and what people do today without it>
APPETITE  : <one sitting | one evening | one weekend | two weekends>
SOLUTION  : <the coarse shape — screens and connections>
RABBIT    : <the risky unknown, and whether it is solved or excluded>
NO-GOS    : <what this will not do>
BET       : go / no-go — decided <date>
```

**No backlog.** A bet not taken is not filed for later; it dies, and if it matters
it will come back and win a future bet on its own merits. A "later" list is where
apps go to quietly rot, and keeping one costs you the clean slate that makes the
next decision easy.

---

## What the bet is worth downstream

The bet is not paperwork. It is the input two other parts of your library have been
missing:

**→ app-forge** gets the appetite and the no-gos. It already takes a good brief in
phase 1; what it has never had is a *budget* and an explicit exclusion list, which
is what turns "build me a tool" into a bounded job.

**→ the tester agent** gets a bar to test against instead of guessing at intent.
This matters more than it looks: your standing note is that the tester's line numbers
are exact but its conclusions needed correcting **4 times out of 4**, and a large
part of that is a tester inferring what "ready" was supposed to mean. Hand it the
bet and two failure modes disappear at once — it stops reporting deliberate no-gos as
missing features, and it starts testing the problem story rather than the feature
list. Give it the PROBLEM and NO-GOS lines verbatim.

**→ system-design** runs between the two when the answer to "will this scale"
is not obvious. Order: `shape-first` (if and how big) → `system-design` (will it
hold) → `app-forge` (build it) → `tester` (is it ready).

---

## Re-pricing table — the book's scale vs yours

| Shape Up says | Here it means |
|---|---|
| Six-week cycle | One evening to two weekends |
| Small batch (1–2 weeks) | One sitting |
| Big batch (6 weeks) | Two weekends — the ceiling, not the default |
| Betting table (a meeting) | One line you write to yourself before saying go |
| Team of three | You + Claude |
| Cool-down (two weeks) | The gap where you deliberately do **not** start the next app |
| Hill chart (a standup artifact) | A single question: *am I still uphill?* |
| Scope hammering (team pressure) | Telling me to cut, out loud, mid-build |
| Shaping track (a person's job) | These five gates, done in ten minutes |

---

## How to use this skill

- "Is this worth building?" / a new idea arrives → run the five gates above
- "It's taking too long" / "it keeps growing" → `reference/stopping-and-scope.md`
- "Should I add this feature?" → `reference/stopping-and-scope.md` (new work needs a **new** bet)
- Setting the appetite, breadboarding, finding rabbit holes → `reference/appetite-and-shaping.md`
- Nobody is using something you built → gate 1, baseline test

## Sources distilled

| Source | Author | What it contributed |
|---|---|---|
| Shape Up (2019) | Ryan Singer, 37signals | Appetite vs estimate, the five-ingredient bet, breadboarding, fat marker sketches, rabbit holes, no-gos, circuit breaker, scope hammering, uphill/downhill, cool-down, baseline |
| The Grug Brained Developer | Carson Gross (creator of htmx) | Complexity as the primary enemy, saying no, the 80/20 "saying ok", Chesterton's Fence, skepticism toward fads, admitting confusion out loud |

**Not included, and why.** *Getting Real* (37signals, 2006) — superseded by Shape Up
from the same authors; its distinct idea ("build half a product, not a half-assed
product") is carried by the appetite mechanism. *The Mom Test* (Rob Fitzpatrick) —
not held; the demand test at gate 1 comes from Shape Up's own **baseline** concept
rather than pretending to carry Fitzpatrick's framework. If that book is ever bought,
it folds into gate 1 cleanly. Grug's code-level half (parsing, visitor pattern,
closures, type systems, DRY, microservices) is excluded on purpose — that is
Claude's end of the table, not yours.

## Reference files

- [reference/appetite-and-shaping.md](reference/appetite-and-shaping.md) — read when setting an appetite or shaping a solution: the appetite ladder, breadboarding, fat marker sketches, rabbit-hole hunting, writing the bet.
- [reference/stopping-and-scope.md](reference/stopping-and-scope.md) — read when a build is running long, growing, or finished: the circuit breaker, the two conditions for extending, scope hammering, uphill vs downhill, cool-down, and Grug's refusals.
