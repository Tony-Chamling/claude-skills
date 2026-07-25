# Library: phases, depth scale, remedies, adjacent skills

Working material for the report. Pick what fits; never copy a set unchanged into a project it doesn't match.

## Phase sets by project type

Choose the closest type, rename phases in the project's own words, merge phases the project doesn't need.

**Software build** (app, website, internal tool, automation):
Plan & scope → Design (UX + technical) → Build → Test → Launch → Run & maintain

**Data / analysis / model** (forecast, dashboard, report, extraction pipeline):
Scope the question → Get & clean the data → Build the model or analysis → Validate against reality → Deliver & explain → Refresh cadence

**Process or system rollout** (new workflow, checklist system, compliance regime, ERP module):
Map the current process → Design the new one → Pilot with one team → Train & document → Roll out → Audit & maintain

**Content / marketing** (campaign, site content, product launch comms):
Strategy & audience → Production → Review & brand consistency → Distribution → Measure & iterate

**Event / one-off delivery** (conference, audit visit, migration weekend):
Plan → Book & coordinate → Prepare materials → Run the day → Wrap up & debrief

**Physical / operations** (store opening, plant change, office move):
Survey & plan → Procure → Execute → Commission & verify → Operate

**Cross-phase skills** — apply to almost every project; list once, not per phase: stakeholder communication, estimation and scoping, risk spotting, documentation as you go.

## Depth scale

Attach one of these to every skill you list. The depth decides the remedy.

- **Enough to follow along** — can read others' work, ask the right questions, and buy wisely. Often reachable in hours; rarely worth hiring for.
- **Working** — can produce the artifact with references at hand; slower than an expert but sound. The typical target for "learn it" remedies.
- **Must be strong** — the outcome's quality depends on real fluency; faking it shows in the result. If nobody on the team is strong and the timeline can't grow one, this is where "bring in help" lives.

## The four levers (remedy decision table)

Choose exactly one primary lever per gap.

| Lever | Choose when | Watch out for |
|---|---|---|
| **Learn it** | The skill is needed repeatedly through and beyond the project, AND working depth is reachable in roughly a fifth of the timeline or less | Learning time silently eats the schedule. Always attach a timebox and a fallback lever if the timebox blows. |
| **Use a tool or service** | A mature tool covers ~80% of the need — managed hosting instead of server administration, template kits instead of visual design, a no-code builder instead of coding, a hosted payment provider instead of payment engineering | The uncovered 20%, and lock-in. Name what the tool does NOT solve. |
| **Change the workflow** | The need can be designed out: cut the feature, narrow the scope, do it manually for version one | Check the objective survives the cut. A scope change that guts the goal is a failure dressed as a remedy. |
| **Bring in help** | The need is one-time, deeply specialized, or costly-if-wrong; or the timeline cannot absorb learning | Costs budget and needs a good brief. Keep review and acceptance in-house — outsourcing the skill must not mean outsourcing the judgment. |

**Hard rule:** security, legal, regulatory compliance, and anything touching other people's private data (health, payments, personal records) are never closed by self-teaching alone. Minimum remedy: an expert review before anything goes live. Say this plainly even if it costs money the user hoped to save.

**Ranking reminder:** blocking-and-early gaps first, blocking-but-late second, quality gaps third, speed/efficiency gaps last. A moderate gap needed in week one usually outranks a scary gap needed in month three — there is time to close the late one.

## Adjacent / underrated skills menu

Pick 3–5 that genuinely fit the project, each with a one-line why tied to THIS project — never the whole list.

- **Version control / backups** — an undo button for everything; non-negotiable the moment work spans more than one person or one week.
- **Writing decisions down as you go** (a running log or README) — the project survives interruptions, handoffs, and "why did we do it this way?"
- **A stakeholder update cadence** — a five-line weekly note prevents the death-by-surprise meeting at week six.
- **Scoping and estimation** — the skill of saying what version one is NOT; the cheapest schedule protection there is.
- **A written test checklist (or automated tests)** — catches the things that break when you change something late, which is exactly when nobody re-checks.
- **Data hygiene** (naming, one source of truth) — half of all "the model is wrong" complaints trace to this, not to the model.
- **Demoing the work** — projects get judged by the demo, not the internals; ten minutes of demo practice changes how the work lands.
- **Monitoring and rollback thinking** — for anything customer-facing: know it broke before the customer tells you, and know how to put it back.
- **Requirements interviewing** — asking users what they DO, not what they want; prevents building the wrong thing efficiently.
- **Vendor / freelancer management** — whenever a remedy is "bring in help", managing that help well is itself a skill; a bad brief wastes the budget.
