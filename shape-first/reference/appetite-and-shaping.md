# Appetite and Shaping

Read this when an idea has passed gate 1 and needs a size and a shape.

Attribution: **(Singer)** = Shape Up, Ryan Singer / 37signals. **(Grug)** = The Grug
Brained Developer, Carson Gross. Everything is re-priced for one person + an AI at
office scale; where the book's own number is different, it is shown.

---

## 1. Setting the appetite

**Appetite: the amount of time we want to spend on a project, as opposed to an
estimate. (Singer)**

The distinction is not pedantry. An estimate is a *prediction about a design that
already exists*. An appetite is a *constraint that produces the design*. You can
only have one of them first, and which one you put first decides whether the project
has a ceiling.

### The ladder

| Appetite | Real time | What fits | Storage |
|---|---|---|---|
| One sitting | 2–3 hrs | One screen, one job, one output | None, or localStorage |
| **One evening** | 4–6 hrs | The default. A real tool with a few views | localStorage / one file |
| One weekend | 12–16 hrs | Multiple screens, a real data model | SQLite / Sheet / Supabase |
| Two weekends | ~30 hrs | The ceiling | Anything, but `system-design` runs first |

Nothing above two weekends is one project. If an idea needs more, it is two ideas
that have not been separated yet — return to gate 1 and find the smaller problem
worth solving on its own.

### Choosing the number

Singer's test for cycle length: **long enough to finish something meaningful, short
enough that you feel the deadline from the beginning.** The second half is the
operative one. If the deadline is not pressing on you from the first hour, the box
is too big and no amount of discipline later will fix it.

Six weeks is that length for three people writing code by hand. With an AI writing
the code, the equivalent pressure arrives at a weekend.

### The question that sets it

Not "how long will this take?" but:

> **"This is worth one evening. What version of it fits in one evening?"**

Anybody can name an expensive solution. It takes real work to reach a simple idea
that fits a small box — and stating the appetite up front turns that into a shared
constraint rather than a fight you have later, at build time, when cutting is
expensive **(Singer)**.

---

## 2. Shaping: the right level of abstraction

Shaped work is **concrete enough to bet on, abstract enough to leave room**. Both
failures are real and they are opposite:

- **Too abstract** — "make invoicing better". Unshaped. Handing this to a builder
  pushes research down to the wrong level, where the time limit makes it undoable
  **(Singer)**.
- **Too concrete** — a field-by-field spec. You have spent your judgement on
  decisions that are the builder's, and left none for the ones that are yours.

Your side of that line is fixed by your own working agreement: you carry vision and
product calls, Claude carries syntax, structure and architecture. Shaping is exactly
the act of stopping at that line.

### Breadboard

Borrowed from electronics: wire up the components and check the circuit works before
caring what the box looks like **(Singer)**. Write only three things:

- **Places** — screens, dialogs, views
- **Affordances** — what you can click or type on each
- **Connections** — which affordance leads to which place

```
Invoice list  --[row click]-->  Invoice detail  --[Mark paid]-->  back to list
              --[Add new]---->  Upload form     --[Extract]----->  Invoice detail
```

That is a complete breadboard. It tests the flow, costs two minutes, and contains no
visual decisions at all — so it cannot start an argument about layout.

### Fat marker sketch

A sketch drawn with a line so thick that detail is **physically impossible**
**(Singer)**. On paper, a real marker. On screen, zoom out until you cannot draw
small. The constraint is the feature: it tests the arrangement without inviting
pixel debate, and it stays honest about what has actually been decided.

Use a breadboard when the question is *how it flows*. Use a fat marker sketch when
the question is *how it is arranged on screen*. Most ideas need only the first.

### Layer cake vs iceberg

Two shapes of work, and telling them apart early prevents the classic mis-size
**(Singer)**:

- **Layer cake** — the effort is proportional to the visible UI. You can size it by
  looking at the screens. Most of your HTML tools are this.
- **Iceberg** — the back end is far heavier than the UI suggests (or the reverse).
  One innocent screen hides a week. Invoice extraction is an iceberg: the UI is a
  file picker, the work is everything after it.

If it is an iceberg, the appetite must be set against the hidden half, not the screen.

---

## 3. Rabbit holes

**Rabbit hole: part of a project that is too unknown, complex, or open-ended to bet
on. (Singer)**

Removing them before betting is **de-risking**, and it is the cheapest work in the
entire process — it happens in a sentence, on paper, before anything exists.

**How to hunt them.** Walk the breadboard and ask at each connection: *do I actually
know how this happens?* The first honest "not really" is the rabbit hole. There is
always one. A project where every part feels equally known has not been examined.

**Then pick one of two exits, explicitly:**

1. **Solve it now, on paper.** Decide the approach in one line and write it into the
   bet. ("Dates come from the filename, not the document body.")
2. **Declare it out of bounds.** It becomes a no-go. This is usually the better
   trade at an evening's appetite.

What you may not do is leave it unnamed and hope. That is the mechanism by which an
evening becomes a week, and it is the single most common failure this skill exists
to prevent.

---

## 4. No-gos

**No-gos: anything specifically excluded from the concept — functionality or use
cases intentionally not covered, to fit the appetite or make the problem tractable.
(Singer)**

The most valuable line in the bet, and the one always skipped. Three jobs:

1. Makes the appetite achievable — an unbounded scope defeats any time box.
2. Kills "while we're in there…" before it starts.
3. Tells the **tester** what not to report as missing. A tester without a no-go list
   invents its own bar and then grades you against it.

Write no-gos as capabilities, not as apologies: *"No multi-user editing. No mobile
layout. No export."* Not *"we didn't have time for export."*

**Where to look, for a project designed before this skill existed.** No-gos live in
the **design doc**, not the handoff. A `HANDOFF.md` records decisions and current
state; a `DESIGN.md` records scope. Check the design doc before declaring gate 5
failed — see `issues-log.md`, 2026-08-23.

**A rejected approach is not a no-go.** "We rejected the vendor cloud / the 4G module
/ the pendrive" bounds *how the thing gets built*. A no-go bounds *what the thing
does*. Counting the first as the second makes an unbounded scope look bounded, which
is the exact failure gate 5 exists to catch.

---

## 5. Must-haves and nice-to-haves

Inside a bet, mark every task one of two ways **(Singer)**:

- **Must-have** — the bet is not delivered without it.
- **Nice-to-have** — marked with a leading `~`. Done only if time remains; cut
  without discussion when it does not.

Marking these **at the start**, not at the deadline, is what makes cutting painless
later. At the deadline everything feels essential, because by then you have already
paid attention to all of it.

```
  Upload + extract fields
  Edit a wrong field
  Save to sheet
~ Bulk upload
~ Dark mode
```

---

## 6. Writing the bet

Six lines, written before you say go:

```
PROBLEM   : <specific story + what people do today without it>
APPETITE  : <one sitting | one evening | one weekend | two weekends>
SOLUTION  : <breadboard — places, affordances, connections>
RABBIT    : <the risky unknown — solved how, or excluded>
NO-GOS    : <what this will not do>
BET       : go / no-go — decided <date>
```

Then hand `PROBLEM` and `NO-GOS` verbatim to the tester when the build is done.

---

## Decision rules

- **If you said a number of hours before you said what it does** → you estimated.
  Throw it out and set an appetite instead.
- **If the appetite is "two weekends"** → assume it is two projects until proven
  otherwise; try to find the one-evening version and see what it costs you.
- **If nothing has been excluded** → the scope is unbounded regardless of the
  stated appetite. Do not proceed to build; write no-gos first.
- **If every part of the project feels equally known** → you have not found the
  rabbit hole. Look again at the connection you understand least.
- **If the shaped solution names specific fields, colours, or libraries** → it is a
  spec, not a shape. Cut back to places, affordances and connections.
- **If you cannot name a person and an occasion for the problem** → gate 1 failed.
  Stop; a good solution to an absent problem is still nothing.
- **If the UI is one screen but the work happens after the click** → iceberg. Size
  against the hidden half.
- **If the idea arrived from you rather than from a user asking twice** → run the
  baseline test out loud before spending anything: what are they doing today, and
  what is actually wrong with it?
