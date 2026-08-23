# Stopping and Scope

Read this when a build is running long, keeps growing, or has just shipped.

Attribution: **(Singer)** = Shape Up, Ryan Singer / 37signals. **(Grug)** = The Grug
Brained Developer, Carson Gross.

---

## 1. The circuit breaker

**Circuit breaker: cancel projects that don't ship in one cycle by default, instead
of extending them by default. (Singer)**

Read the two words that carry it: *by default*. The rule is not "never extend" — it
is that the **default flips**. Ordinarily a project that overruns gets more time
unless someone argues it down; here it dies unless someone argues it up. Nothing
else in this skill works without that flip, because an appetite you extend on request
is not a constraint, it is a suggestion.

The downside is capped at the appetite. That is what makes a bet safe to take.

### The two conditions for extending

Extending is allowed, rarely, and only when **both** hold **(Singer)**:

1. **The outstanding tasks are true must-haves** that survived every attempt to
   scope-hammer them away.
2. **The remaining work is entirely downhill** — no unsolved problems, no open
   questions.

Condition 2 is the sharp one. **Any uphill work left at the deadline points to an
oversight in the shaping, not a shortage of time.** Unknowns are too risky to bet on
a second time. The correct move is not more hours — it is to stop, return the project
to shaping, and bet on something else next. If the hole gets patched, it can win a
new bet later on its merits.

At your scale, the honest version: if a one-evening build is unfinished at the end of
the evening *and* something is still unknown, it does not get Saturday. It goes back
to gate 1.

---

## 2. Scope hammering

**Scope hammering: forcefully questioning a design, implementation, or use case to
cut scope and finish inside the fixed time box. (Singer)**

It is a verb you perform mid-build, out loud, not a phase. The questions:

- Is this a **must-have**, or is it a `~nice-to-have` wearing a disguise?
- What is the version of this that takes an hour instead of five?
- Does this serve the **problem story** from gate 1, or a different problem that
  turned up while building?
- If this were missing at ship, who notices — and do they matter to the bet?

Grug's version of the same move, and the more useful framing when the pressure is on:
**pursue the 80/20 solution — the one that delivers the core value without the bells
and whistles (Grug).** He calls the underlying skill *saying ok*: you cannot say no
to everything, so say yes to the cheap 80% and no to the expensive 20%.

**Your lever specifically:** you do not cut scope by editing code, you cut it by
telling me to. "Hammer that" mid-build is a complete instruction. Use it early —
cutting at hour one is free, cutting at hour five means throwing away work.

---

## 3. Uphill and downhill

Every piece of work sits somewhere on a hill **(Singer)**:

- **Uphill** — unknowns remain. Unsolved problems, open questions. *"I don't yet
  know how this will work."*
- **Downhill** — all unknowns are solved; only execution is left. *"I know exactly
  what to do, it just isn't typed yet."*

The point of the distinction is that **"80% done" is meaningless while uphill**. Work
with unknowns in it has no honest percentage — a problem you have not solved could
take an hour or a week, and no amount of confidence changes that. Downhill work can
be estimated; uphill work cannot.

The full **hill chart** is a diagram a team updates for standups. At your scale it
collapses to one question, asked whenever a build feels slow:

> **Am I still uphill?**

- Still uphill at the deadline → circuit breaker. Back to shaping. Do not extend.
- Downhill at the deadline → scope-hammer the must-haves and finish.

### Discovered vs imagined tasks

**Imagined tasks** are the ones you listed by thinking about the project. **Discovered
tasks** are the ones that only appear once real work starts **(Singer)**. Discovery is
normal and is not a planning failure — but discovered tasks are the ones that eat
appetites, because they arrive already feeling essential. Every discovered task gets
scope-hammered like anything else, and most become `~nice-to-have`.

---

## 4. After it ships

### Let the storm pass

Shipping generates work. Feature releases beget feature requests; even purely visual
changes draw pushback, occasionally loud **(Singer)**. Give it a few days before
reacting. Remember who the change was for.

### Stay debt-free — the gentle no

Requests arriving after a ship are **raw ideas**. They are not shaped, so they are not
buildable, and saying yes to one takes away your freedom later — Singer's exact
framing is that a yes is **debt**. A no does not kill the idea; it sends it back to
compete for the next bet on its merits.

> **New work needs a new bet.** The thing you just shipped was one bet. If that part
> of the product needs more, that is a second bet, made deliberately — not an
> extension of one already settled.

This is the rule that keeps a working app from becoming a permanently-open project,
and it is where most of your apps are actually at risk: they work, they ship, and
then they accrete.

### Cool-down

Between cycles, 37signals take two weeks with nothing bet on it — bugs, loose ends,
and the next betting table **(Singer)**. At your scale the shape that matters is the
restraint, not the duration:

> **The gap where you deliberately do not start the next app.**

Cool-down is when you find out whether the last thing is actually used. Skipping it
is how a library of half-adopted tools accumulates — each one shipped, none of them
checked. Go back and run the baseline test on the *previous* build before betting on
the next one.

---

## 5. Grug's refusals

Complexity is the primary enemy — not bugs, not performance **(Grug)**. The
practical defences, filtered to the ones that apply to someone directing a build
rather than typing it:

- **Saying no is the best defence.** The cheapest complexity to remove is the kind
  that was never added. Every "could it also…" is a bet nobody made.
- **Chesterton's Fence.** Do not remove code, a column, or a step until you know why
  it is there. Applies hardest to your GAS and Sheets systems, where a strange column
  usually encodes a real rule someone relied on and nobody wrote down.
- **Small refactors, never big ones.** Large rewrites frequently fail. "Rebuild it
  properly" is the most expensive sentence available to you; prefer a series of
  changes each of which leaves a working app.
- **Be skeptical of fads.** Most revolutionary approaches are recycled, and many were
  abandoned for reasons that still hold. Your own tooling record is the evidence:
  four out of four tooling claims failed when checked against real files.
- **Say "this is too complex for me" out loud.** Grug's point is that senior people
  admitting confusion is *load-bearing* — it is the signal that stops a project from
  proceeding on shared pretence. If a design cannot be explained to you in plain
  English, that is a finding about the design, not about you.
- **Front end: prefer simple.** Low complexity beats framework sophistication. This
  is already your house default — single-file HTML — and it is the right one.

---

## Decision rules

- **Deadline reached, work still uphill** → circuit breaker. Back to shaping. Never
  extend. Uphill at the deadline means the shaping was wrong, and more hours do not
  fix a wrong shape.
- **Deadline reached, work all downhill, only true must-haves left** → both
  conditions met; a short extension is legitimate. Rare.
- **Deadline reached and you want to extend "just a bit"** → assume no. If it is
  worth more time it is worth a new bet, made deliberately.
- **Scope grew mid-build** → identify whether the new work is a discovered task or a
  different problem. Different problem → no-go it, and it can win its own bet later.
- **A feature request arrives after ship** → gentle no. It is a raw idea; it needs
  shaping and a new bet.
- **You are about to "rebuild it properly"** → stop. Series of small changes, each
  leaving a working app.
- **You want to delete something you don't understand** → Chesterton's Fence. Find
  out why it is there first.
- **You cannot explain the design in plain English** → say so out loud. Do not
  proceed on pretence.
- **The build shipped and you are already planning the next one** → skip nothing:
  run cool-down, and baseline-test the thing you just shipped before betting again.
