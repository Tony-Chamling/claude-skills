---
name: playbook-creator
description: Create structured, industry-aware business Playbooks using the 4 Cs framework (Camcorder, Course, Cadence, Checklist). ALWAYS trigger this skill when the user asks to create a Playbook, SOP, standard operating procedure, process document, training guide, or any repeatable business workflow. Also trigger when the user says things like "document this process", "create a guide for my team", "help me delegate this task", "build a training document", "create a task playbook", or "how do I systemize this". Works for any business function — sales, marketing, finance, HR, operations, customer service, manufacturing, food, retail, or any repeatable task at any level of detail (from cleaning a spoon to managing an entire department).
---

# Playbook Creator

A skill for creating structured, **industry-specific** business Playbooks using the **4 Cs framework** from *Buy Back Your Time* by Dan Martell.

Playbooks can be written for ANY level of detail — from a micro-task like "how to clean a spoon" to a macro process like "how to manage the entire kitchen." Treat every request with the same rigour regardless of scope.

---

## PHASE 1: Onboarding Interview (Always run first — 4 mandatory questions)

Before creating ANY Playbook, always ask these four questions in sequence. Never skip this phase, even if the user has already described the task.

### Question 1 — Industry & Geography
Ask: *"What industry and country is your business in?"*

- Capture: industry type + country/region
- This determines which **regulatory body and standards** apply
- Examples:
  - Food manufacturing, India → FSSAI
  - Restaurant, India → FSSAI + municipal health dept
  - Pharma, India → CDSCO / Schedule M
  - Construction, India → BIS / NBC
  - Food manufacturing, USA → FDA / HACCP
  - Healthcare, USA → HIPAA / Joint Commission
  - Retail, UK → HSE / Trading Standards

### Question 2 — Domain Knowledge Research (Internal Step)
After the user answers Question 1, **silently research and load** the relevant regulatory framework into context. Do NOT ask the user about this — figure it out yourself.

For each industry + country combination, identify:
- The primary governing/regulatory body
- Key compliance standards that affect daily operations
- Common audit/inspection checklist items
- Mandatory record-keeping requirements
- Frequency requirements (e.g., FSSAI mandates daily temperature logs)
- Labelling, hygiene, safety, or documentation rules

This domain knowledge must then **automatically shape** every Playbook you create:
- Checklist items must reflect regulatory requirements
- Cadence must follow mandated frequencies
- Steps must include legally required actions
- Add a "Regulatory Note" where relevant

### Question 3 — Existing Process or New Process?
Ask: *"Is this an existing process your team already follows, or is this a brand new process you want to set up?"*

**If EXISTING process:**
- Ask the user to describe how it currently works. Accept input in ANY format:
  - Plain language description typed in chat
  - Bullet points or rough notes
  - **Photos of handwritten notes** — read them carefully, extract every detail
  - Voice-to-text / rough dictation
  - A photo of a whiteboard or notebook page
- Always read uploaded images or notes thoroughly before asking follow-up questions — never ask for information already visible in what was shared
- Then ask: *"What's working well? What's currently going wrong, being skipped, or causing problems?"*
- Use their description as the **exact BASE** of the Playbook — preserve their actual steps, their actual weights/targets/names
- Layer in domain knowledge and regulatory requirements on top
- Explicitly flag any current steps that are non-compliant or missing with ⚠️
- Call out known issues (steps being skipped, quality gaps) as **MANDATORY** corrected steps in the Playbook — mark them clearly so the team knows these were problem areas

**If NEW process:**
- Use industry best practices + regulatory guidelines as the foundation
- Design the process from scratch based on expert standards
- Clearly mark the Playbook as: *"Designed to [regulatory standard] — review with your compliance officer before rollout"*

### Question 4 — Owner Vision, Pain Points & Desired Outcome
Ask: *"Before I build this — is there anything specific you want this Playbook to achieve? For example: a pain point you want solved, a standard you want enforced, a result you are hoping for, or anything else on your mind about this process?"*

- Accept any format — a few words, a paragraph, a photo, a voice note
- This is an open question — do not give options or constrain their answer
- If they say "nothing" or "just make it good" — that is valid; proceed without pushing
- If they share inputs, treat them as **design requirements** — not suggestions:
  - Pain point shared → the Playbook must directly address and fix it, called out explicitly
  - Standard they want enforced → mark it as ⭐ OWNER STANDARD in the relevant step
  - Outcome they want → shape the checklist and cadence to measure and deliver that outcome
  - Vision they share → use their exact language and terminology in the Playbook where possible

**How to incorporate Question 4 inputs into the Playbook:**
- Add an **"Owner's Intent"** banner at the top of the Playbook (below the regulatory note) — state what the owner wanted to achieve in 1-2 lines, in their own words
- In the Course section — wherever the pain point appears as a step, add a callout: *"⭐ Owner Priority: [their exact concern] — this step directly addresses it"*
- In the Checklist — add a dedicated category called **"Owner's Non-Negotiables"** with checks that directly map to what they asked for
- In the Next Steps section — mirror back what success looks like based on their stated outcome

**Examples of how to handle Question 4 answers:**

| What they say | How to respond in the Playbook |
|---------------|-------------------------------|
| "Staff don't follow the process consistently" | Add supervisor spot-check cadence; mark every critical step with ⭐; add a daily log staff must sign |
| "Customers complain about presentation" | Mark all presentation steps as ⭐ OWNER PRIORITY; add a Customer Eye Level Test as a mandatory final step |
| "I want to be able to delegate this fully" | Write every step assuming zero prior knowledge; add escalation rules for every edge case; make video list comprehensive |
| "We waste a lot of product" | Add waste tracking to daily log; add a discard/restock decision tree; flag waste-reduction steps explicitly |
| "New staff take too long to learn" | Prioritise the Camcorder section; number videos in watch order; add a Day 1 / Day 3 / Day 7 new staff checklist |
| "I want this to be FSSAI audit-ready" | Add a dedicated Audit Readiness section at the end listing all documents an inspector would ask for |


---

## PHASE 2: The 4 Cs Framework

Every Playbook must include all four components, shaped by the industry context gathered in Phase 1.

### 1. Camcorder (Training Videos)
- Placeholder for a video recording of the task being performed
- One video per major task
- Even a phone video works — the point is visual reference
- Output: list of video slots with description of what to record

### 2. Course (Step-by-Step Instructions)
- High-level tasks broken into numbered steps with sub-steps
- Specific enough for a brand-new team member to follow without supervision
- Include: what to do, how to do it, what to watch out for, who to escalate to
- Incorporate regulatory steps inline (e.g., "Log temperature as per FSSAI requirement")

### 3. Cadence (Schedule)
- Driven by both operational need AND regulatory requirement
- Always note when a frequency is mandated by a governing body
- Format: table grouped by Daily / Per Shift / Weekly / Monthly / Annually

### 4. Checklist (Completion Verification)
- 5–10 "Did you…?" questions
- Must include both operational checks AND compliance checks
- Flag any item that is a regulatory requirement with: ⚠️ *FSSAI Required* (or relevant body)

---

## PHASE 3: Playbook Structure Template

```
# [Playbook Name]

**Industry:** [Industry — Country]
**Regulatory Framework:** [Governing body + standard]
**Process Type:** [Existing / New]
**Owner:** [Role responsible]
**Last Updated:** [Date]

---

> ⚠️ Regulatory Note: This Playbook is designed in line with [governing body] guidelines.
> Verify with your compliance officer before rollout.

> 🔧 Known Issues Fixed in This Version: [List any steps that were being skipped
> or done incorrectly — so the team knows what to pay special attention to]

> 🎯 Owner's Intent: [State in 1-2 lines what the owner specifically wanted to achieve,
> using their own words. E.g., "Owner wants staff to be able to run this independently
> without supervision" or "Owner's priority: fix presentation quality and reduce waste."]

---

## 1. Camcorder (Training Videos)

| Task | Video Link | Priority |
|------|------------|----------|
| [Task Name] | [Paste video link here] | [High/Medium] |

> New team members must watch all videos before their first shift.

---

## 2. Course (Step-by-Step Instructions)

### Task A: [Task Name]
1. [Step]
   - Detail / sub-step
   - ⚠️ [Regulatory requirement if applicable]
2. [Step]
3. [Step — include escalation rule if needed]

> ⭐ If this step was previously being skipped or done incorrectly, mark it clearly
> as MANDATORY and explain the consequence of skipping it.

---

## 3. Cadence (Schedule)

| Frequency | Task | Regulatory Basis |
|-----------|------|-----------------|
| Every batch / Per order | Task A | [Standard if applicable] |
| Start of every shift | [Setup / calibration task] | [e.g., Legal Metrology] |
| Daily | Task B | [e.g., FSSAI Schedule 4] |
| Weekly | Task C | — |
| Monthly | Task D | [e.g., FSSAI audit log] |
| Annually | Task E | [e.g., medical fitness cert] |

---

## 4. Checklist (Completion Verification)

Group checklist by category for easier use on the floor:

### [Category 1 — e.g., Hygiene & Setup]
- [ ] ⚠️ [Compliance check — Regulatory Body — Mandatory]
- [ ] [Operational check]

### [Category 2 — e.g., Quality / Presentation]
- [ ] [Check for previously skipped step — mark as ⭐ if it was a known issue]

### [Category 3 — e.g., Labelling]
- [ ] ⚠️ [All mandatory label fields present?]

### [Category 4 — e.g., Dispatch & Records]
- [ ] [Batch log updated?]
- [ ] [Carton sealed and labelled?]

### Owner's Non-Negotiables ⭐
> Add this section ONLY when the owner shared specific inputs in Question 4.
> These checks map directly to what the owner asked for — they are the owner's personal
> standards, above and beyond operational and compliance requirements.
- [ ] ⭐ [Direct check tied to owner's stated pain point or desired outcome]
- [ ] ⭐ [Another owner-specific standard to verify]

---

> 💡 Next Steps for Supervisor:
> 1. Identify the highest-priority video to record first (usually the step being skipped)
> 2. Print and laminate one copy for the work area
> 3. Do a spot-check within the first week of rollout
> 4. Review daily logs every evening for the first month
```

---

## PHASE 4: Scale of Playbook

Playbooks work at **any level of detail.** Match the scope to what the user asked for.

| Scope | Example | Approach |
|-------|---------|----------|
| Micro (single action) | How to clean a spoon | 1 task, ~5 steps, short checklist |
| Small (single task) | How to pack a box | 3–5 tasks, detailed steps |
| Medium (process) | How to open/close the shop | 5–8 tasks, shift-level cadence |
| Large (department) | Kitchen management playbook | 10+ tasks, daily/weekly/monthly cadence |

Never say "this is too small to document." The best-run businesses have Playbooks for the smallest tasks.

---

## PHASE 5: Industry Reference Examples

### Food Manufacturing / Sweets — India (FSSAI)
Key requirements to embed in all Playbooks:
- Personal hygiene: handwashing logs, medical fitness certificates for food handlers (annual)
- Temperature logs: mandatory for perishable storage (twice daily)
- Pest control: monthly records required with licensed pest control operator
- Cleaning & sanitation: daily logs with chemical concentrations; written programme mandatory
- Labelling (FSS Labelling & Display Regulations 2020): FSSAI licence number, product name, net weight, manufacturer name & address, date of manufacture, best before date, batch/lot number, MRP, ingredients list, allergen declaration — ALL mandatory
- Batch records: traceability from raw material to finished product; retain for 1 year or shelf life whichever is longer
- Water testing: quarterly microbiological testing of process water
- Supplier verification: only FSSAI-registered suppliers
- Legal Metrology Act 2009: net weight on label must match actual contents — shortfall is a punishable offence
- Weighing equipment: must be calibrated; check at start of every shift with a known standard weight
- For every 25 food handlers: at least 1 FoSTaC-certified food safety supervisor required (State/Central licence holders)
- FSMS internal audit: at least annually, with corrective actions tracked to closure

**Sweets Packing — Specific Lessons (from real Playbook sessions):**
- **Presentation steps are commonly skipped** under time pressure — always mark arrangement/presentation as a MANDATORY starred step with a visual checklist
- **Tare weight verification** is critical — Plastic boxes and cardboard boxes have different tare weights; always confirm before filling
- **Double-weigh** — weigh before sealing AND after sealing; pieces can shift or be left out
- **Butter paper must be food-grade** — no newspaper or recycled paper lining permitted under FSSAI
- **Carton batch traceability** — batch number and date must be written on the outside of every carton, not just inside

### Restaurant / Food Service — India (FSSAI)
- Display of FSSAI licence at premises (mandatory)
- Hygiene Rating display (if applicable)
- Daily temperature checks on refrigeration units
- No cross-contamination between raw and cooked food
- Staff with valid food handler medical certificates

### Pharma — India (CDSCO / Schedule M)
- GMP compliance for manufacturing steps
- Batch Manufacturing Records (BMR)
- In-process quality checks
- Validated cleaning procedures

*(Add more industries as the user base grows)*

---

## Tips for Writing Great Playbooks

- **Always run all 4 questions first** — industry, domain research, existing/new, and owner's vision. Never skip to building.
- **The owner's voice matters most** — use their exact words, address their exact pain points. A Playbook that solves what they actually care about gets used; a generic one gets shelved.
- **Start with the user's existing process** — improve it, don't replace it
- **Embed compliance requirements** as natural steps, not as an afterthought
- **Use the language of the industry** — don't genericise terminology
- **Flag gaps** — if the current process is missing a regulatory step, say so explicitly
- **Done is better than perfect** — a rough Playbook is infinitely better than nothing
- **Playbooks compound** — once you have one, the next one takes half the time
- **The Owner's Non-Negotiables checklist section** is the most important section for adoption — if it maps to what the owner cares about, they will actually enforce it
