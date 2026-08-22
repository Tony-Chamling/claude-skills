---
name: business-autopilot
description: >-
  Decide which operating system a business task belongs in — Delegation Sheet,
  FMS (Flow Management System), Checklist, or PMS — and how to build, roll out and
  scale it, distilled from the Business Autopilot workshops (2026-05-02, 2026-05-22)
  and their blueprints. Use whenever the question is how to systemise, delegate or
  stop firefighting: "should this be a checklist or an FMS", "how do I delegate
  this", "nobody is using the system I built", "how do I structure the FMS", "who
  should own this step", "how do I roll this out to the team", "which tasks should I
  digitise first", "how do I get more out of AI in operations", "we keep firefighting
  the same problem". Also for Google Forms digitisation, Workspace and cloud
  security setup, EA-led delegation, and the roles around a process (Doer, Data Entry
  Operator, Process Coordinator, Problem Solver). Indian SME context. Do NOT use for
  writing the SOP document itself (playbook-creator / process-doc) or for building
  the sheet or app (google-sheets-ops-tracker / app-forge) — this decides the shape,
  those build it.
---

# Business Autopilot

The systems layer of an owner-run business: what to put where, who touches it, and
how to roll it out so people actually use it. Distilled from two Business Autopilot
workshops and their strategic blueprints.

> **Read this first.** The goal is not automation. It is **reclaiming time** — the
> stated end state is an owner who handles operations one day a week. The success
> metric is blunt: *if your free time is going up, you are doing it right; if it is
> going down, something is wrong.* Any system that fails that test is wrong no
> matter how sophisticated it looks. This is an Indian SME context — small teams,
> WhatsApp-first field staff, Google Workspace, real budget limits.

---

## The one decision — which system does this task belong in?

Almost every systemisation question is really this question asked sideways. Run the
task through these four in order; the first match wins. Getting this wrong is the
most expensive mistake available, because a task in the wrong system feels like
friction forever and the team quietly abandons it.

| # | System | The task looks like | Trigger |
|---|---|---|---|
| 1 | **Delegation Sheet** | One-off, isolated, non-recurring — "fix this specific thing" | Somebody asks |
| 2 | **FMS** — Flow Management System | Predictable step-by-step process, start to finish | An **event** (order placed, notice received, candidate applies) |
| 3 | **Checklist** | Recurring, must happen at a set time | The **clock** (daily, 1st–15th, monthly) |
| 4 | **PMS** — Project Management System | Parallel, unpredictable, unique; >2–3 days; needs daily planning | A **project** starts |

The distinguishing question is **what starts the task**. A person asking → Delegation
Sheet. An event → FMS. The calendar → Checklist. A project → PMS. Two tasks that
look identical belong in different systems if different things trigger them.

Worked examples from the source: order-to-delivery, purchasing, HR hiring and
GST/Income-Tax notices are **FMS**. Machine maintenance and GST returns filed
between the 1st and 15th are **Checklists** — miss them and you are firefighting.
Construction phases, unique manufacturing and video production are **PMS**.

> Full detail, plus the foundations that must exist first:
> [reference/system-selection.md](reference/system-selection.md)

---

## The mindset that makes it stick

These are the named rules from the workshops. They exist because systemisation fails
for behavioural reasons far more often than technical ones.

- **Foundation First** ("Autopilot before the Broom") — build the basic systems
  before attempting clever automation.
- **Level 1 vs Level 2 Operations** — Level 1 is firefighting and abandoning your own
  work to fix hiccups. Level 2 is identifying what you believe only you can do, and
  successfully delegating it. Know which one you are in.
- **The 80/20 Rule, applied to firefighting** — find the 20% of tasks causing 80% of
  the daily firefighting and systemise those first. The reframe that matters: stop
  asking "how many FMS do I need" and ask "how many processes on my plate force me
  to firefight". Even a 20% reduction is a win; think in percentages, not
  all-or-nothing.
- **SSG — Start, Simple, and Ghatiya** — do not chase perfection on day one. You do
  not need perfect timestamps, flawless turnaround times, or complex decision loops
  to begin.
- **KTJ — Karo To Jaano** — you only understand a system by implementing it. Stuck on
  complex logic? Skip it, do the easy parts first.
- **Habit Stacking** (from *Atomic Habits*) — systems fail when they disrupt an
  existing routine. Bolt the new step onto something the team already does on
  autopilot: *after [existing action], I will do [new action]*.
- **Boil the Frog Slowly** — introduce one tick mark into an existing habit, let it
  form, then stack. Never a drastically new routine on day one.
- **Consistency over Volume** — 10 pages of reading a day at the same time beats
  bursts. The same logic drives system adoption.

**Why the behavioural rules outrank the technical ones:** a technically perfect
system with no adoption produces nothing. If a built system is going unused, the
diagnosis is almost always Habit Stacking or Boil the Frog Slowly — it asked for a
new routine instead of attaching to an old one.

---

## The 90-day sequence

From the strategic blueprint. Useful when the answer to "where do I start" needs to
be a plan rather than a principle.

| Phase | Deliverables |
|---|---|
| **Month 1 — Infrastructure** | Move your 3 highest-frequency manual logs to Google Forms. Provision a business-domain Workspace with custom email. Put the team on a password vault (Bitwarden / 1Password) and enforce 2FA. |
| **Month 2 — Delegation** | Move daily task management into an EA-managed Delegation Sheet. Activate AI seats for executives and analysts. Run alignment sessions to clear pipeline bottlenecks. |
| **Month 3 — Cognitive layer** | Point AI agents at raw data flows (procurement parsing, transcription indexing). Write down prompt books and domain context. Establish habit-stacking checkpoints. |
| **Ongoing — Scale & governance** | Extend forms to secondary and field workflows. Map the operational matrix to FMS and IMS. Audit AI vendor privacy settings quarterly. |

---

## How to use this skill

- **"Should this be a checklist or an FMS?"** — use the decision table above; read
  [reference/system-selection.md](reference/system-selection.md) if the task is
  ambiguous or spans systems.
- **"How do I structure / roll out / fix an FMS?"** — read
  [reference/fms-operations.md](reference/fms-operations.md). Roles, checkpoint
  counts, the rollout sequence, splitting and connecting flows.
- **"Nobody is using it."** — read the mindset rules above first, then the rollout
  section of `fms-operations.md`. This is an adoption problem, not a build problem.
- **"How do I get more out of AI here?"** — read
  [reference/ai-leverage.md](reference/ai-leverage.md).
- **"Which forms should I build first?"** — the 10-to-3 Rule and CARMA, in
  `system-selection.md`.

---

## Where this bites at VKSG

*Applying the source to this business — flagged as application, not as something the
workshops said about VKSG specifically.*

- **You are the MIS Executive** — one of the Core 5 accounts, and adjacent to the
  Data Entry Operator role the FMS material calls "the grease in the machine". The
  role definitions in `fms-operations.md` are describing your seat.
- **The Delegation Sheet is the EA's tool, not the owner's.** The workshop names this
  as the single most common misconception: the owner gives tasks to the EA, the EA
  delegates and logs. That matches how it is actually used here.
- **The Daily Accounting Checklist with zero usage** is the textbook case for Habit
  Stacking and Boil the Frog Slowly. The build was never the problem.
- **The Looker Studio dashboard question has a direct answer in the source:** avoid
  tools like Looker Studio when they make the system harder for others to adopt.
  Build for the end-user. That is a vote, not a verdict — but it is the source's
  vote.
- **The Vendor Quotation Analyser** demonstrated in workshop 1 is the skill already
  built here. The workshop's framing — an AI agent replacing a two-day manual
  procurement task — is the benchmark to hold it to.

---

## Sources distilled

| Source | Date | What it contributed |
|---|---|---|
| Workshop: Business Autopilot Systems & AI Integration | 2026-05-02 | Digitisation, CARMA, 10-to-3, cloud & Workspace setup, security, AI fundamentals, agents |
| Workshop: Flow Management Systems & AI Scaling | 2026-05-22 | The four categories, mindset rules, FMS roles and structure, complex flows, AI Impact Equation |
| AI-Driven Autopilot Systems & Workshop Strategies (blueprint) | — | Formalised pillars, 90-day timeline, ledger reconciliation |
| AI Integration Plan for Business | — | Integration pillars and roadmap |

**Scope limit:** these are workshop *summaries*, not full transcripts, and two
sessions referenced (Checklists deep-dive, 2026-05-29 flowchart review) are not in
the material. Where the source is thin — Checklists and PMS especially — this skill
says so rather than inventing depth.

---

## Reference files

- [reference/system-selection.md](reference/system-selection.md) — choosing the
  system, CARMA, the 10-to-3 Rule, and the foundations that must exist first.
- [reference/fms-operations.md](reference/fms-operations.md) — running an FMS:
  roles, structure, rollout, and complex or parallel flows.
- [reference/ai-leverage.md](reference/ai-leverage.md) — the AI Impact Equation,
  tool choice, practical use cases, prompting, and privacy.
