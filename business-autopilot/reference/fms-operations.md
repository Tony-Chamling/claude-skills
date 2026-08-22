# Running an FMS

Read this when building, structuring, rolling out or fixing a Flow Management
System — or when a system has been built and nobody is using it.

## Contents
- [The CCTV Analogy — what an FMS is for](#the-cctv-analogy--what-an-fms-is-for)
- [The four roles](#the-four-roles)
- [Structuring the flow](#structuring-the-flow)
- [The four-step rollout](#the-four-step-rollout)
- [System dynamics](#system-dynamics)
- [Complex and parallel processes](#complex-and-parallel-processes)
- [Decision rules](#decision-rules)

---

## The CCTV Analogy — what an FMS is for

**An FMS is a monitoring tool, not an instructional stencil.**

Think of a CCTV camera that records whether an employee turned the office lights on.
It monitors *whether the job was done within the timeline*. It does not teach anyone
how to do a job they already know.

This single distinction resolves most FMS design arguments. The moment an FMS starts
carrying instructions, it becomes a training document that the doer must read,
maintain and argue with — and it collapses under its own weight. Keep it a
scoreboard, not a manual. (Where instructions genuinely are needed, that is a
separate SOP document, not an FMS column.)

---

## The four roles

Responsibilities must be **strictly separated**, because friction between them is the
main way an FMS dies.

### The Doer
The person executing the task.

**Do not share the FMS sheet with them initially.** Teaching a doer an
ever-evolving FMS adds friction and invites the "this is double work" complaint —
which is the most common reason a system is abandoned. Their job is unchanged; the
system watches, it doesn't reassign.

### The Data Entry Operator (Proxy / MIS Executive)
**"The grease in the machine."** They bridge the gap: checking what has actually been
completed and ticking it off in the FMS on the doers' behalf.

This role is what lets the doers' experience stay uninterrupted while the system
still gets fed. It is not administrative overhead — it is the mechanism that makes
non-disruption possible.

### The Process Coordinator (PC)
A facilitator who strictly monitors **Turnaround Times (TAT)**.

**The PC never marks tasks as done.** That separation is deliberate: the moment the
person chasing the deadline can also close the deadline, the measurement becomes
worthless. When a deadline breaches, the PC calls the doer, asks what the bottleneck
is, and raises a ticket.

### The Problem Solver
Steps in to resolve specific bottlenecks escalated by the PC. Escalation has a
destination, so a stuck task has somewhere to go other than back to the owner.

---

## Structuring the flow

Manage multiple timelines with a phased approach:

| Phase | Contains |
|---|---|
| **Pre-Production** | Requirement gathering, prerequisites, conceptualisation, parallel design, advance payments |
| **Production / Execution** | The multiple steps running simultaneously |
| **Post-Production** | Final payments, customer feedback, references |

The phases matter because they are where naturally parallel work lives. Forcing a
genuinely parallel stage into a linear step list is what produces an FMS nobody can
tick off honestly.

---

## The four-step rollout

**Rollouts are non-negotiable and always follow the same four steps:**

1. **Inform your data entry operator.**
2. **Align your logos.**
3. **Link the PC for the rollout.**
4. **Update management once completed.**

The order encodes the dependency: the person who will actually feed the system is
told first, the system is made recognisable, the person who monitors it is connected,
and only then is completion reported upward. Reporting to management before the DEO
and PC are wired in produces a system that exists on paper and nowhere else.

---

## System dynamics

- **Keep it simple.** Start with a basic **3 to 4-step** FMS that saves two hours a
  week. That is a complete, successful first system — not a prototype for something
  bigger.
- **Checkpoints: 5 to 7**, up to 15 if genuinely needed. Track major checkpoints
  rather than micromanaging every minor step; over-granular tracking creates double
  entry, which creates the complaint that kills adoption.
- **Do not edit an active FMS.** You cannot add or delete columns or steps in a
  running flow. If changes are needed, **create a new one — it takes 15 minutes.**
  This is cheaper than it sounds and avoids corrupting in-flight rows.
- **Delay ERP integration.** Disconnect from the ERP initially. Build a manual
  flowchart and understand the fundamental flow first. Integrating before the flow is
  understood hard-codes a misunderstanding.
- **Tool selection — build for the end-user.** Avoid overcomplicating with tools like
  Google Looker Studio if they make the system harder for others to adopt. The
  fanciest layer is worth nothing if the people who must use it won't.
- **Speed of iteration is the point.** Systems can be created, deployed and scrapped
  quickly with current tools. Do not pay consultants for "lifetime guarantee" setups
  or AMCs — that pricing model assumes a permanence that no longer exists.

---

## Complex and parallel processes

**Split the FMS when one row branches into many.** If a single process diverges — one
Indent generating multiple Purchase Orders, one job opening yielding multiple
candidates — break it into separate flows. The rule of thumb is literal: *split
whenever one row of data branches out into multiple rows.*

**Connect flows with a form.** Set the final step of the first FMS to "fill out a
Google Form". The submission automatically triggers the start of the next FMS. This
is how a long process stays as several short, honest flows rather than one
unmaintainable one.

**Backtracking for part deliveries.** For staged fulfilment — 5,000 units ordered,
arriving in batches of 500 — use backtracking formulas that subtract received
quantities from the total, rather than treating each batch as a separate order.

**Genuinely parallel steps.** When work happens simultaneously in different
departments (say steps 4 and 5), map *both* to trigger from the completion of the
same preceding step (step 3), using the drop-down reference menu. Chaining them
artificially makes one department wait on another for no reason.

---

## Decision rules

- **If the FMS is teaching someone how to do their job** → it is the wrong artefact.
  It monitors; it does not instruct.
- **If the doer is being asked to maintain the sheet** → move that to the Data Entry
  Operator. Doer friction is the leading cause of abandonment.
- **If the PC can mark tasks complete** → the TAT measurement is void. Separate it.
- **Threshold: 3–4 steps** for a first FMS, saving ~2 hours a week.
- **Threshold: 5–7 checkpoints**, 15 maximum. More than that means micromanagement
  and double entry.
- **If a change is needed to a live FMS** → build a new one (15 minutes). Never edit
  in place.
- **If one row is producing multiple rows** → split the FMS.
- **If two steps sit in different departments and don't depend on each other** →
  trigger both from the same preceding step, don't chain them.
- **If the ERP is in the picture on day one** → disconnect it, flowchart the process
  manually first.
- **If adoption is the problem, not function** → the failure is Habit Stacking. Bolt
  the step onto an existing routine and reduce it to a single tick mark, then grow it.
- **Tell:** "this is double work" from a doer means the FMS is tracking at too fine a
  grain, or the doer is being made to feed it. Both are design faults, not attitude
  problems.
- **Tell:** a system that management can see and the floor cannot use was rolled out
  in the wrong order. Restart at step 1 — inform the DEO.
