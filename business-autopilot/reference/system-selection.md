# Choosing the system, and the foundations underneath it

Read this when a task's home is ambiguous, when deciding what to digitise first, or
when the basic infrastructure isn't in place yet.

## Contents
- [The four systems in detail](#the-four-systems-in-detail)
- [CARMA — the rollout cycle](#carma--the-rollout-cycle)
- [The 10-to-3 Rule](#the-10-to-3-rule)
- [Why structured data, not spreadsheets](#why-structured-data-not-spreadsheets)
- [Cloud and Workspace foundations](#cloud-and-workspace-foundations)
- [Cloud security — the 95% sweet spot](#cloud-security--the-95-sweet-spot)
- [Bridging low-tech staff](#bridging-low-tech-staff)
- [Financial ledger hygiene](#financial-ledger-hygiene)
- [Decision rules](#decision-rules)

---

## The four systems in detail

The framing: *to free yourself from day-to-day operations you do not need
complicated logic — you simply need to plug the right tasks into the right systems.*

### 1. Delegation Sheet — one-off tasks
Isolated, non-recurring work. A Google Form feeds a tracker, functioning much like
an Executive Assistant.

**The misconception worth naming:** it is **not** the owner's tool for assigning work
to staff. It is primarily the **EA's**. The owner gives tasks to the EA; the EA
delegates them onward, logs everything, tracks deadlines, and uses the sheet in
executive meetings to review completion scores.

The master sheet is hidden by default. It can be used to delete tasks or fix small
errors — but the better fix is training the EA not to make them.

### 2. FMS — Flow Management System — step-by-step processes
Predictable, time-bound, process-driven workflows triggered by a specific event.
Examples given: order-to-delivery, purchasing, HR hiring, GST / Income Tax notices.

Everything about running one is in
[fms-operations.md](fms-operations.md).

### 3. Checklists — time-triggered recurring tasks
Tasks that must happen at set intervals. Missing them is what produces firefighting.
Examples: machine maintenance; GST returns between the 1st and 15th.

**Source limitation, stated honestly:** the Checklists deep-dive was scheduled for
2026-05-29 and is not in this material. What is here is the category definition and
its trigger, not a build method. Don't over-read it.

### 4. PMS — Project Management System — parallel and unique work
Work that doesn't follow linear steps, has highly variable timelines, or runs more
than 2–3 days requiring daily planning. Examples: construction phases, unique
manufacturing, video production.

Also thin in the source — the category is defined, the mechanics are not.

---

## CARMA — the rollout cycle

A Google Form is merely a tool. A tool does not enforce a workflow; the cycle around
it does:

**C**reate → **A**lign → **R**oll-out → **M**onitor → **A**ccountability

Skipping straight from Create to Roll-out is the common failure — the form exists,
nobody agreed to it, nobody watches it, nobody is answerable for it, and it dies
quietly. Alignment and Accountability are the two most-skipped and most load-bearing
letters.

---

## The 10-to-3 Rule

Do not invent new workflows. Look at the manual collection mechanisms that already
exist — registers, notebooks, spreadsheets. **If you have 10 manual spreadsheets,
pick the 3 easiest and convert those to Google Forms.**

This works because an existing manual process has already proven three things:
somebody needs the data, somebody is willing to record it, and the fields are
already settled. A brand-new workflow has proven none of them.

Stuck choosing? Delegate the thinking: *"I am in the [industry] business. I want to
create Google Forms for data collection. Which 5 forms should I make?"*

---

## Why structured data, not spreadsheets

Spreadsheets are formatted for **human readability**. Letting staff click into cells
and type freely destroys data integrity — and with it any chance of data-driven
decisions or AI readiness later.

Forms collect in a strict, structured format. The rule is not "forms are nicer"; it
is that unstructured entry poisons everything downstream.

**Evidence from the workshop:** dispatch entries, security-gate tracking and petty
cash logs were digitised and operations did not halt. A retail owner, with automated
photo tracking via Google Forms, left their shop unattended for the first time on
2026-05-01.

---

## Cloud and Workspace foundations

- **Parallel Systems** — if OneDrive, Notion or an ERP is already in use, do **not**
  replace it. Run Google Workspace alongside. Replacement projects stall; parallel
  adoption doesn't.
- **Own your domain.** Personal `@gmail.com` addresses mean the *employee* owns the
  business data, and it reads as unprofessional. Use a custom domain so the
  organisation owns the account.
- **The Core 5 Accounts** — Owner, Executive Assistant, MIS Executive, Process
  Coordinator, Data Entry Operator. These five seats are the minimum for the systems
  in this skill to have anyone to run them.
- **Licensing strategy** — standardise tiers within a team. Use multiple domains so
  an advanced AI-tier licence can sit on one while staff hold standard licences on
  another. Annual payment freezes the price.

---

## Cloud security — the 95% sweet spot

Not comprehensive security; the small set that removes most of the risk before
moving operations into the cloud.

- **Password reuse is the exposure.** One weak platform being breached exposes every
  account sharing that password.
- **Use a cloud password manager** — Bitwarden or 1Password. Not spreadsheets, not
  the browser. Master password should be a passphrase, e.g. a favourite film line.
- **Stop using SMS for OTPs.** It is unencrypted, ancient, and can be delayed or
  hijacked via eSIM switching. Use TOTP — Google Authenticator or Bitwarden's
  built-in generator — which works offline and rotates every minute.

---

## Bridging low-tech staff

**Do not disrupt the labourers.** If factory or field staff are comfortable sending
photos and messages on WhatsApp, forcing them onto Google Forms breaks the data flow
you already have.

**The Data Entry Bridge:** a Data Entry Operator monitors the WhatsApp feed and enters
that data into the structured forms. The staff's experience is unchanged; the data
still lands structured. This is the same principle as Habit Stacking, applied to a
whole channel rather than a single step.

**Use WhatsApp Business**, not standard WhatsApp — standard supports only basic
lists, while Business adds the tagging system needed to track operations such as a
guard's 24-hour shift.

---

## Financial ledger hygiene

From the blueprint, for reconciliation that survives a digital audit:

- **Bank-channel priority** — route business expenses, operational fees and
  receivables through direct bank channels so the digital transaction log stays clean.
- **Single-entry mapping** — keep a strict 1:1 match between a physical receipt and a
  specific ledger row.
- **Advance capital separation** — track customer deposits on separate advance sheets,
  or cash flow and margin both read wrong.

---

## Decision rules

- **What starts the task decides the system.** A person asking → Delegation Sheet. An
  event → FMS. The clock → Checklist. A project → PMS.
- **If it recurs on a date and missing it causes firefighting** → Checklist, not FMS.
- **If it takes more than 2–3 days and needs daily planning** → PMS, not FMS.
- **If the owner is assigning it personally and it happens once** → Delegation Sheet,
  and route it through the EA rather than direct to the doer.
- **Before building any form, ask whether a manual version already exists.** If yes,
  digitise that. If no, it is probably not one of the easiest 3.
- **Never let staff type into spreadsheet cells** for data you intend to analyse.
- **If an existing tool already does the job** (OneDrive, Notion, ERP) → run in
  parallel; do not migrate.
- **Threshold: 10 manual spreadsheets → convert exactly 3.** Not all ten.
- **If a password is stored in a spreadsheet or browser** → move it to a vault
  before anything else in the cloud plan proceeds.
- **If SMS is the second factor** → replace with TOTP.
- **Tell:** operations halting during digitisation means the form replaced a habit
  instead of attaching to one. Back it out and stack instead.
