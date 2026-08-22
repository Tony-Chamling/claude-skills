# Distillation — how to write the reference files

Read this at Step 6. Extraction is mechanical; this part is the craft, and it is
where a distillation either becomes a tool or becomes a book report nobody opens.

## Contents
- [The test every line must pass](#the-test-every-line-must-pass)
- [Worked example: the same chapter, twice](#worked-example-the-same-chapter-twice)
- [Section template](#section-template)
- [Budgets](#budgets)
- [Decision rules — the payload](#decision-rules--the-payload)
- [Holding several sources in one file](#holding-several-sources-in-one-file)
- [What to cut](#what-to-cut)
- [Self-check before writing](#self-check-before-writing)

---

## The test every line must pass

> Could a reader **act** on this line without going back to the book?

If no, it is a summary and it should not be in the file. This one test replaces most
rules, because almost every bad distillation fails it the same way: it records what
the chapter *was about* instead of what the chapter lets you *do*.

The instinct to summarise is strong and it is wrong here. A summary is optimised for
someone deciding whether to read the book. A distillation is optimised for someone
who is never going to read the book and needs to make a decision this afternoon.

---

## Worked example: the same chapter, twice

Take a chapter on the Theory of Constraints. Both versions below are the same length.

### Bad — a summary

> This chapter explains Goldratt's Theory of Constraints. The author argues that
> every system has a bottleneck that limits its overall output, and that improving
> non-bottleneck resources does not increase throughput. He uses the example of a
> manufacturing plant to illustrate how local efficiencies can be misleading. The
> chapter concludes by introducing the five focusing steps as a method for ongoing
> improvement.

Everything there is true and none of it is usable. It tells you the chapter exists.
A reader still cannot find their bottleneck, still doesn't know what to do about a
tempting local improvement, and would have to read the book to act.

### Good — a distillation

> **The Five Focusing Steps** (Goldratt) — the improvement loop.
> 1. **Identify** the constraint — the one resource where work queues up.
> 2. **Exploit** it — get more out of it without spending money (stop it idling
>    through lunch, stop it processing defects, stop it doing work others could do).
> 3. **Subordinate** everything else to it — other resources run at *its* pace, not
>    their own maximum.
> 4. **Elevate** it — only now spend money: hire, buy capacity, outsource.
> 5. **Repeat** — the constraint moves once it is broken. Never let inertia make
>    step 4's answer permanent.
>
> **Why subordinate feels wrong and is right:** running a non-bottleneck at full
> speed produces inventory the bottleneck cannot consume. The plant looks busier and
> earns less. Local efficiency is not throughput.
>
> **Decision rule:** before approving any efficiency improvement, ask whether it is
> at the constraint. If not, it converts cash into inventory. Refuse it.
>
> **The tell:** work piling up in one place while people elsewhere look busy. That
> pile is the constraint, and it is where every rupee of improvement belongs.

Same word count. The second one answers a question the reader arrived with, names
the framework precisely enough to look up or cite, keeps the author's exact
terminology, and ends with something to *do*. Note also what it does not do: it
does not reproduce the book's prose, its plant example, or its narrative — it
reconstructs the mechanism in fresh words.

---

## Section template

Adapt it; don't fill it in mechanically. Empty sections should be deleted, not left
with "N/A" — a heading with nothing under it costs tokens and implies a gap that
isn't there.

```markdown
## <Theme or framework name — the author's exact wording>

**In one line:** <what this is and when it fires>

### How it works
<The mechanism, in your own words. Steps if it is a procedure, criteria if it is
a judgement. This is the section that earns the file.>

### When to use it
<The trigger conditions. Be specific enough to recognise in the wild.>

### When it fails
<Anti-pattern, limitation, or the situation where the author's advice is wrong.
A framework with no stated failure mode gets over-applied.>

### Worked example
<One concrete case walked end to end — reconstructed compactly, never copied.
This is what a reader comes back for, and the single biggest lever on usefulness.>

### Dated
<Only if applicable: what in here is a product of its era and should not be
applied literally today.>
```

---

## Budgets

| | Reference depth | Study depth |
|---|---|---|
| **Prose source** (management, business, narrative) | 800–1,200 tokens | 1,000–1,800 tokens |
| **Technical source** (code, tables, formulas, standards) | 1,200–1,800 tokens | 2,000–3,000 tokens |

Per theme, not per chapter. Reference depth strips worked examples and keeps
decision-ready essentials; study depth keeps them.

These are targets, not caps. A dense theme may run over and a thin one under — and
a thin one should be *allowed* to stay thin. **Never pad to hit a number.** If a
theme lands at 400 tokens honestly, that is the finding: the source had less in it
than its page count suggested, and saying so is more useful than inflating it.

Whole-file targets, matching the existing house skills: `SKILL.md` 6–16 KB, each
reference file 7–15 KB. Past 15 KB a theme has usually become two themes.

---

## Decision rules — the payload

Every reference file ends with a **Decision rules** section. It is the part most
likely to be read under time pressure, and the part that justifies the whole
exercise, so it goes last where it is easy to find rather than buried mid-file.

Five kinds of line belong here, roughly in order of value:

1. **If/then rules** — "If the index is below a falling long moving average, take no
   new long positions." Complete enough to act on without the surrounding prose.
2. **Thresholds and defaults** — the specific numbers the author commits to. These
   are disproportionately valuable because they are the hardest thing to reconstruct
   from memory and the first thing a reader wants.
3. **Trade-off tables** — competing options scored on the dimensions the source
   cares about, so a reader can choose under their own constraints.
4. **Tells and smells** — fast recognition heuristics. "If you see X, you are
   probably in situation Y."
5. **Order of operations** — when the sequence itself carries the insight, as with
   gates that must not be skipped.

What does **not** belong: bare term-to-definition rows. Definitions live in the
prose above. If a line does not help someone decide something, it is in the wrong
section.

---

## Holding several sources in one file

This is the capability that per-chapter output cannot offer, and the reason the
house shape is themes rather than chapters. Three situations, three treatments:

**They agree.** Collapse into one rule and attribute jointly — `(O'Neil, Weinstein,
Darvas)`. Agreement across independent sources is the strongest signal in the whole
distillation, and stacking the names is how a reader sees that strength at a glance.

**They disagree.** Keep both, name the disagreement, and say what decides between
them. Flattening two credible sources into one averaged rule destroys the most
useful thing you found. Write it as: "X says A; Y says B; A applies when <condition>,
B when <condition>."

**Only one covers it.** Attribute singly and, where it matters, note that it is
unreplicated. A framework only one source argues for is weaker evidence than one
four sources converge on, and the reader deserves to know which they are holding.

Attribution is not academic politeness here — it is load-bearing. Without it, a
merged file becomes an anonymous mush in which the reader cannot tell a consensus
rule from one author's hobbyhorse.

---

## What to cut

Cut aggressively. The value is in the ratio, and every one of these is a common way
distillations bloat:

- **Biography and anecdote** — unless the anecdote *is* the mechanism.
- **Chapter recaps and transitions** — "having established X, we now turn to Y".
- **Motivational filler** — a surprising share of business books; near-zero content.
- **Repetition** — books repeat deliberately for retention. A skill should not.
- **The obvious** — if a competent practitioner already knows it, it is noise.
- **Anything you could not verify in the text.** If you cannot `grep` it, do not
  claim the author said it. Reconstructing a plausible-sounding framework the book
  does not contain is the worst failure available here, because it is invisible.

Keep, always: named frameworks, specific numbers, decision criteria, stated failure
modes, and anything the source is unusually specific about. Specificity is the
signal that the author actually knew something.

---

## Self-check before writing

Run these against the extracted text, not from memory:

```bash
# Does the framework I am about to name actually appear?
grep -ci "five focusing steps" "$WORK/full_text.txt"

# Pull its real context before writing about it.
grep -n -i "five focusing steps" "$WORK/full_text.txt" | head -5
sed -n '3410,3480p' "$WORK/full_text.txt"
```

Then, before declaring the skill done:

- Every framework named appears in the source. No invented ones.
- No passage copied verbatim; everything is synthesis.
- Each reference file ends with Decision rules.
- Multi-source files attribute every framework.
- Dated material is flagged, not passed on straight.
- Nothing was padded to hit a budget.
- `SKILL.md` starts with `---` and carries no UTF-8 BOM, or the harness will ignore
  the skill entirely and give no error.
