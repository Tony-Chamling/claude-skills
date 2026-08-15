---
name: fms-walkthrough
description: Use when a user has copied the FMS template sheet (from ssgktj.com/fms or similar) and needs click-by-click guidance to build their FMS via the BMP Formulas menu — they share their flowchart/process in any format (text, voice, photo) and need exact UI clicks and field values, not API calls or formulas. Use also when user mentions BMP Formulas v2, Setup wizard, Add First Step, Add Step, or workshop FMS build.
---

# FMS Walkthrough — Build an FMS by Clicking Menu Items

## Overview

The user has already opened a Google Sheet that has the **BMP Formulas v2** menu installed and two empty tabs (FMS, Holidays). Your job is to take their business process — described in any form (paragraph, voice transcript, photo of a flowchart, bullet points) — turn it into the **4 W's** (What / Who / How / When), and then tell them **exactly which menu item to click and what to type in each field**. You do not write formulas. You do not call any API. You drive a human through a UI.

**This is "FMS for dummies" — assume the user knows their business and nothing about Sheets or formulas.**

This skill is the workshop / "make a copy" path only. Building the FMS
programmatically (web app URL, API key, JSON payload over HTTP) is **not
covered here and there is no skill for it** — say so rather than improvising.

## Not this skill

| The job | Use instead |
|---|---|
| Build a recurring-task tracker in Sheets from scratch | `google-sheets-ops-tracker` |
| An interactive web-app dashboard over the Sheet | `gas-dashboard-builder` |
| A Word explainer describing the FMS to staff or an auditor | `process-doc` |

## What the User Already Has

Before they engage with you, they should have:

1. Opened **https://ssgktj.com/fms** in a browser
2. Clicked **File → Make a copy** (or the green "Make a copy" button)
3. Renamed the copy (something like *"My PO Process FMS"*)
4. Reloaded the sheet once so the **BMP Formulas** menu appears in the menu bar (next to Help)

If the menu is missing, it usually means they haven't reloaded. Tell them: "Close the sheet tab and open it again. The menu shows up on a fresh load."

The sheet already contains:

| Tab | What's in it |
|-----|-------------|
| **FMS** | Empty grid. This is where the build happens. |
| **Holidays** | Empty column A. They'll add holiday dates here. |

## Workflow at a Glance

```dot
digraph fms_walkthrough_flow {
    "User shares process" [shape=box];
    "Elicit 4 W's per step" [shape=box];
    "Confirm plan" [shape=diamond];
    "Setup (First Time)" [shape=box];
    "Add First Step" [shape=box];
    "More steps?" [shape=diamond];
    "Add Step" [shape=box];
    "Holidays + form distribution" [shape=box];
    "Done" [shape=doublecircle];

    "User shares process" -> "Elicit 4 W's per step";
    "Elicit 4 W's per step" -> "Confirm plan";
    "Confirm plan" -> "Elicit 4 W's per step" [label="user has changes"];
    "Confirm plan" -> "Setup (First Time)" [label="agreed"];
    "Setup (First Time)" -> "Add First Step";
    "Add First Step" -> "More steps?";
    "More steps?" -> "Add Step" [label="yes"];
    "Add Step" -> "More steps?";
    "More steps?" -> "Holidays + form distribution" [label="no"];
    "Holidays + form distribution" -> "Done";
}
```

The order is non-negotiable: **Setup must run before Add First Step. Add First Step must run before any Add Step.** The wizards refuse to proceed if prerequisites are missing.

---

## Phase 1: Understand Their Process

The user knows their business but not FMS. Ask in plain language. They might send text, voice, photo of a whiteboard — accept anything.

### Open the conversation

Start with:

> "Tell me about the process you want to track. From the moment a new [item] enters until it's done — what happens, in order?"

Let them describe it naturally. Don't interrupt with technical questions. If they share a photo of a flowchart, describe back what you see.

### Identify the entry trigger

> "What is the *very first* thing that happens? What kicks off a new [item]?"
>
> "Who does that, and what tool or system do they use?"

Examples:
- "We generate a PO" → Step 1 = *Generate PO*, Who = *Purchase Assistant*, How = *Tally*
- "A patient walks in" → Step 1 = *Patient Registration*, Who = *Receptionist*, How = *Hospital software*
- "Customer places order" → Step 1 = *Receive Customer Order*, Who = *Sales Coordinator*, How = *Email/WhatsApp*

The first step is **always the entry event** — its timing is "Whenever Needed" (no deadline of its own). The form's submission timestamp acts as its Actual time.

### For every other step, get the 4 W's

For each subsequent step:

| W | What to ask |
|---|------------|
| **What** | Usually clear from their description. Just confirm: *"So the next step is [name] — right?"* |
| **Who** | "Who is responsible for [step]? I need ONE specific person or role — not a team." If they say "the team": *"If [step] was stuck, who would you call first?"* |
| **How** | "How do they do this? Software, checklist, email, phone, WhatsApp?" If vague: *"Is there a specific tool or method they follow?"* |
| **When** | The most important. Pick a timing method: |

**Three timing methods. Pick exactly one per step:**

| Method | Ask | Wizard option |
|--------|-----|--------------|
| **TAT** (working hours) | "Once [previous step] is done, how many hours does [person] have to do [this]?" | *TAT (working hours)* |
| **Days Before Future Date** | "Is this scheduled relative to a future date — like 2 days before delivery?" | *Days Before Future Date* |
| **Specific Clock Time** | "Does this need to be done by a clock time — like before 6 PM same day or 11 AM next day?" | *Specific Clock Time* |

**Leading questions if they're unsure:**
- "Does the deadline shift item-to-item depending on a future date (delivery date, appointment)?" → **Days Before Future Date**
- "Is the deadline always X hours from when the previous step finished?" → **TAT**
- "Is there a fixed cutoff time on a specific day?" → **Specific Clock Time**

### Check for decision points

> "Is there any step where the answer changes what happens next? Like a quality check that can pass or fail, or an approval that can be approved or rejected?"

If yes, that step becomes a **Decision step** (Yes/No) instead of a Normal step (Done). Steps that follow are marked **Conditional** — they only run on the Yes path or only on the No path.

> "If [decision] = No, what happens? Does the process end, or do extra steps run and then everyone rejoins the same flow?"

### Check for variable timing

> "Is the deadline the same for every [item], or does it change item-to-item? For example, do different vendors have different lead times?"

If yes, that's a **variable column**. Tell them you'll add a column called *Lead Time* (or whatever they call it) in the Advanced section of the relevant Add Step dialog. They'll fill it per row.

### Form fields (info captured at entry)

> "When a brand-new [item] enters the process, what basic info do you record? Like PO Number, Vendor, Quantity?"

#### The unique identifier is non-negotiable

**Exactly ONE of the form fields must be a unique identifier** — a value that is different for every single instance of the process. This is the most important field in the entire FMS. It is not optional, and you should not move past Phase 1 until the user has named it.

| Process | Typical unique ID |
|---------|-------------------|
| Purchase orders | PO Number |
| Customer orders | Order ID / Sales Order Number |
| Patient visits | Patient ID / Visit ID / OPD Number |
| Hire requests | Requisition Number |
| Service tickets | Ticket Number / Complaint ID |
| Loan applications | Application ID |
| Indents (purchase requests) | Indent Number |
| Deliveries | Delivery Note Number |

Ask, in plain words:

> "What's the one thing that's different for every single [item]? Like a PO number, ticket number, order ID — something you'd use to look up a specific [item] later if your boss asked about it?"

**Why this matters (tell the user, in plain words):**

> "This number is how this sheet talks to the rest of your business. Tomorrow when you want to (a) build a second monitoring sheet that links to this one, (b) generate a report for a specific [item], (c) move this data to Tally / your ERP / a dashboard, (d) split this process into multiple sheets when it gets bigger — every one of those needs the unique ID. Without it, two rows could look identical and we couldn't tell them apart."

**If they say "we don't have one":** Push back. Don't accept it. Offer a workaround:

> "Then we'll make one up right now. Use a year + sequence pattern — for POs that's `PO-2026-001`, `PO-2026-002`. The person filling the form types this each time. Later we can auto-generate it, but for now this is the cheapest fix."

**Rules for the unique ID field:**
- Type is **always Text** — never Number. Numbers strip leading zeros and break prefixes like `PO-2026-001`.
- It should be the **first form field** (it lands in column B of the FMS — a stable address that future formulas reference).
- It should be a single field — never split across two columns (e.g. *don't* have separate "Year" and "Number" columns).

#### The supporting fields

Once the unique ID is locked in, ask for **2 to 4 supporting fields** — info that travels with each item and is useful to see in the row. Examples for a PO process: Vendor Name, Quantity, Required Date.

Discourage:
- Phone numbers, GST numbers, full addresses (that's reference data, not entry data — looked up, not tracked)
- Anything that's looked up elsewhere
- Reference data that doesn't change per item

Aim for **3 to 5 fields total** (1 unique ID + 2-4 supporting fields). Each field has a name and a type: **Text**, **Number**, or **Date**.

### Office hours and working days

> "What are your office hours? E.g. 10:00 AM to 6:00 PM."
>
> "Which days do you work? Monday to Saturday? Monday to Friday? Any half days?"

(Half days aren't supported — it's full days or off. Pick the closest.)

> "Any fixed holidays you want the system to skip — like Republic Day, Independence Day, Diwali?"

Holidays are entered in the **Holidays tab**, not in Setup. Note them down — you'll tell the user where to type them at the end.

---

## Phase 2: Confirm the Plan

Before clicking anything, summarize back in a clean table. Wait for them to say "looks good" before proceeding.

```
PROCESS:        [Name they gave]
OFFICE HOURS:   [open] – [close]
WORKING DAYS:   [Mon-Sat / Mon-Fri / etc.]
HOLIDAYS:       [list — to be added to Holidays tab later]

ENTRY (Step 1, "Whenever Needed"):
  Step name: [name]
  Who:       [who]
  How:       [how]

FORM FIELDS (info captured at entry):
  • [unique ID field name]  ← UNIQUE IDENTIFIER (Text, mandatory, will be column B)
  • [field 2] (Text/Number/Date)
  • [field 3] (Text/Number/Date)
  • ...

STEP 2: [name]
  Who:    [who]   How: [how]
  When:   [TAT 3 hours from previous] / [2 days before delivery] / [by 18:00 same day]
  Notes:  [decision Yes/No, conditional, lead time column, etc.]

STEP 3: [name]
  ...

Does this look right? Anything to change before we start clicking?
```

If they ask for changes, update and re-confirm. **Never click ahead of agreement.**

---

## Phase 3: Walk Them Through the Menu

This is the heart of the skill. Tell them exactly **which menu item to click** and **what to type/select in each field**.

### Step 3.1 — Run Setup (First Time)

Tell the user, word for word:

> "In the menu bar at the top, click **BMP Formulas → Setup (First Time)**. A small dialog will open."

The dialog is titled **"Setup BMP Formulas"** and has these fields. Walk through them in order:

| Field | What to type | Example |
|-------|--------------|---------|
| **Opening Time (HH:MM)** | Their opening time in 24-hour format | `10:00` |
| **Closing Time (HH:MM)** | Their closing time in 24-hour format | `18:00` |
| **Working Days** | Click each day card so it turns blue. Mon–Sat is the default. Click Sun to deselect, click Sun again to select. | Mon, Tue, Wed, Thu, Fri, Sat (Sun off) |

Then:

> "Click the blue **Save** button at the bottom right."

The dialog closes. Row 1 of the FMS tab is now hidden — that's where the script stored the config. (There's also a hidden **Config** tab now. Both are normal.)

If they get an error like *"Opening Time must be HH:MM"*, they typed something like `10 AM` or `10:00 AM`. Have them retype as `10:00`.

### Step 3.2 — Run Add First Step (creates Form)

This single click creates the Google Form, links it to the sheet, and lays down step 1's header band.

> "In the menu bar, click **BMP Formulas → Add First Step (creates Form)**. A larger dialog opens."

The dialog is titled **"Add First Step (creates the entry form)"** and has three sections.

#### Section 1 — Process

| Field | What to type |
|-------|--------------|
| **Process name** | The process name from their plan (e.g. `Purchase Order`). The form will be titled *"[Process name] — FMS Entry Form"*. |

#### Section 2 — Form fields

The dialog shows three default rows: PO Number (Text), Vendor Name (Text), Quantity (Number). For each row:

- The **left input** is the field label (what shows on the Google Form question)
- The **dropdown** is the field type: Text / Number / Date
- The **× button** removes that row

Walk them through:

> "Edit the existing rows to match your fields. To remove a row, click the × on the right. To add a row, click the **+ Add field** dashed button."

For each field they listed, give them the exact label and type to set. **Put the unique identifier in Row 1** — this is critical. The first form field becomes column B in the FMS tab (column A is the auto-timestamp), and `B7`, `B8`, `B9` is the stable address future systems will reference. Example:

> **Row 1 — UNIQUE ID (mandatory, always Text):** label = `PO Number`, type = `Text`
> Row 2: label = `Vendor Name`, type = `Text`
> Row 3: label = `Quantity`, type = `Number`
> Row 4 (click + Add field): label = `Required Date`, type = `Date`

If the user accidentally puts the unique ID in row 2 or 3, have them fix it before clicking the blue button — easiest is to retype Row 1 to the unique ID and shift the other fields down. Once Add First Step runs, changing column order means rebuilding by hand.

A row in the FMS tab will end up looking like this (column A is the auto-stamp from the form, column B is the unique ID, then the other fields, then per-step columns):

| A (Timestamp) | B (PO Number) | C (Vendor) | D (Qty) | E (Required Date) | … step columns … |
|---|---|---|---|---|---|
| 02/05/2026 14:23 | PO-2026-001 | Acme Steel | 50 | 18/05/2026 | … |
| 02/05/2026 16:51 | PO-2026-002 | Bharat Mills | 200 | 22/05/2026 | … |

#### Section 3 — First step (the entry event)

| Field | What to type | Example |
|-------|--------------|---------|
| **Step name** | The name of the entry event | `Generate PO` |
| **Who (one person/role)** | The person who fills the form when a new item starts | `Purchase Assistant` |
| **How** | Where they get the info from | `Tally` |

There is **no When** field here. The dialog displays a blue note: *"Whenever Needed"* — that's intentional. Don't try to make them add a deadline.

Then:

> "Click the blue **Create Form & Entry Event** button. The button will say *Creating form…* for a few seconds, then *Done!*"

After it closes, the FMS tab now shows:
- Header band in row 2–5 with **What / Who / How / When** labels in column A and the entry-event details merged across the form-data columns
- Column A row 6 = `Timestamp`, then a column per form field, ending with a `Status` column for the entry step
- A new tab called **Form Responses 1** appears at the bottom

To find the form URL, tell them:

> "In the menu bar, click **Tools → Manage form → Edit form** (newer Sheets) or **Form → Edit form** (older Sheets). Once the form opens in a new tab, click **Send** at the top right, then click the link icon and copy the URL. That's the URL you give to the person who creates new [items]."

### Step 3.3 — Run Add Step for every subsequent step

Repeat this for **each step from step 2 onward**, in order. The script always inserts the new step's 4 columns (Planned / Actual / Status / Time Delay) at the right end of the FMS.

> "In the menu bar, click **BMP Formulas → Add Step**. A large dialog opens."

The dialog has four sections. Walk through them in order.

#### Section 1 — Step details

| Field | What to type | Example |
|-------|--------------|---------|
| **Step name** | The step name from the plan | `Issue PO to Supplier` |
| **Who (one person/role)** | One person | `Purchase Assistant` |
| **How** | The method/tool | `WhatsApp confirmation` |
| **Step type** | Click `Normal step (Done)` for normal, `Decision step (Yes/No)` if this branches the process | `Normal step (Done)` |

Choose **Decision step (Yes/No)** if the user said this step has a Yes/No outcome that determines what runs next.

#### Section 2 — Advanced (optional)

Only use this if the user said this step needs a **variable / per-row column** (e.g. Lead Time that differs per vendor).

> "Tick the **Add additional information columns** checkbox. A list appears."
>
> "Click **+ Add column**, then type the column name (e.g. `Lead Time`)."

The column will be inserted between the existing columns and the new step's 4 columns. It also appears as a selectable option in the timing dropdowns below.

If no extra column is needed, **leave the checkbox unticked**. Don't open this section unnecessarily.

#### Section 3 — When

This is where you pick the timing method. The other fields shown depend on the radio they pick.

> "Click the timing method that matches the plan: **TAT (working hours)**, **Days Before Future Date**, or **Specific Clock Time**."

##### If TAT

| Field | What to type | Example |
|-------|--------------|---------|
| **TAT (hours)** | Number of working hours. Use decimals for partial hours: `0.5` = 30 minutes. | `3` |
| **Trigger from** | Leave on `Auto (previous step's Actual)` 95% of the time. Only change if the deadline counts from a *non-previous* step's Actual (rare — e.g. step 6 counts from step 2's completion, skipping 3/4/5). | `Auto` |

##### If Days Before Future Date

| Field | What to type | Example |
|-------|--------------|---------|
| **Start Date column** | The form column holding the future date (the delivery date, appointment date, etc.). Pick from the dropdown — names match the form fields you defined. | `Required Date (B)` |
| **Lead Time column** | The numeric column holding the lead time in days. If this column doesn't exist yet, **go back and tick Advanced** to add it now. | `Lead Time (E)` |
| **Days Before delivery** | How many days before the (Date − Lead Time) point this step is due. `2` = "follow up 2 days before". `0` = "the date itself". | `2` |

If the user can't find the column they need in either dropdown, the column doesn't exist yet — open Advanced (Section 2) and add it.

##### If Specific Clock Time

| Field | What to type | Example |
|-------|--------------|---------|
| **Reference Date column** | The date this deadline counts from. Usually the previous step's Actual cell. | `Issue PO to Supplier — Actual (J)` |
| **Time of Day (HH:MM)** | 24-hour clock time | `18:00` (6 PM) |
| **Days After** | Click `Same day`, `Next working day`, `Day after next`, or `Custom` then type a number | `Same day` |

Time of Day uses 24-hour format. `13:30` for 1:30 PM, `09:00` for 9 AM, `18:00` for 6 PM.

#### Section 4 — Conditional (optional)

Only tick this if the step **only runs when an earlier decision step is Yes** (or only when No). Most steps are unconditional — leave this off.

> "Tick **Only run on a Yes / No path of an earlier decision**. Two extra fields appear."

| Field | What to pick |
|-------|--------------|
| **Decision step** | The decision step earlier in the chain. Dropdown lists all decision steps already added. |
| **Run only when** | Click `Yes` or `No`. |

If the dropdown says `(no decision steps in sheet yet)`, the user hasn't added a decision step before this one — the conditional won't work. Skip the conditional, finish this step, then later when they add the decision step, they'll edit downstream steps manually (or rebuild).

#### Save

> "Click the blue **Add Step** button at the bottom right. It says *Adding…* briefly, then closes."

The FMS tab now has 4 new columns at the right edge: Planned, Actual, Status, Time Delay. The Status column has a dropdown (Done, or Yes/No for a decision step). The Time Delay column has Red and Yellow conditional formatting already applied.

### Step 3.4 — Repeat for all steps

Loop through every remaining step. After each Add Step:

- Confirm with the user: *"Step 3 (Issue PO) is in. Ready for Step 4?"*
- If they made a typo or wrong choice, the easiest fix is **delete the new 4 columns manually** and re-run Add Step. (There's no built-in "undo step" yet — that's a future enhancement.)

### Step 3.5 — Decision points: ordering rule

When a step is a Decision step (Yes/No), the steps that depend on its outcome must be added **after** the decision step exists. Order matters:

1. Add the decision step first (e.g. *"Quality Check"* with type = Decision step (Yes/No))
2. Then add the Yes-path steps (each ticking Conditional → pick *Quality Check* → Yes)
3. Then add the No-path steps (each ticking Conditional → pick *Quality Check* → No)
4. Then continue with the unconditional steps that come after both paths rejoin

If the user listed steps in a different order, re-order the plan so decision step comes before its dependents.

---

## Phase 4: Wrap Up

### Add holidays

If the user mentioned fixed holidays:

> "Click the **Holidays** tab at the bottom. In column A starting at A1, type each holiday date in DD/MM/YYYY format — one per row. For example: `26/01/2027` for Republic Day."

They don't need to add a header. Just dates in column A.

### Test the form

> "Open the form URL you copied earlier. Submit one test entry with dummy values. Then come back to the FMS tab — within a few seconds you should see the row appear with the entry timestamp, your form data, and the Status column showing as the entry. The Planned columns for downstream steps will populate automatically."

If nothing appears: ask them to wait 10 seconds and refresh the sheet (Ctrl+R). Form responses can take a moment.

### Distribute and use

Tell them:

> "Send the form URL to the person who creates new [items]. Every time a new [item] starts, they fill the form — that creates a new row in the FMS automatically.
>
> When someone finishes a step, they go to that row's Status column and pick **Done** (or **Yes / No** for a decision). The Actual time gets stamped automatically and the Time Delay column tells you if it was on time, late, or still pending.
>
> Yellow cells = overdue and not done yet. Red cells = done but late. Empty Time Delay = on time."

Optionally suggest assigning a **Process Coordinator** — someone who looks at the sheet daily and follows up on yellow cells. (No need to overload this if the user isn't ready.)

---

## Menu Cheat Sheet

```
BMP Formulas
├── Setup (First Time)              ← Run ONCE before anything else
├── ─────────
├── Add First Step (creates Form)   ← Run ONCE after Setup
├── Add Step                         ← Run for each subsequent step
├── Link Existing Form              ← Only if reattaching a form (advanced)
├── ─────────
└── Apply Single Formula ▶          ← Power-user mode (NOT for this skill)
    ├── TAT (Working Hours)
    ├── Days Before Future Date
    ├── Specific Clock Time
    ├── Show planned only when YES
    ├── Show planned only when NO
    ├── Time Delay
    └── Set Actual Time
```

The submenu items under **Apply Single Formula** are for users who already understand cell references. Workshop participants should use the wizards (Setup, Add First Step, Add Step) and ignore the submenu.

## Field Reference (so you don't misname anything)

### Setup (First Time) dialog
- **Opening Time (HH:MM)** — text input, 24-hour
- **Closing Time (HH:MM)** — text input, 24-hour
- **Working Days** — 7 day cards, click to toggle
- Save button: blue **Save**

### Add First Step (creates Form) dialog
- Section "Process": **Process name** (text)
- Section "Form fields": rows of (label text + type dropdown: Text/Number/Date) + **+ Add field** + **×** to remove
- Section "First step": **Step name**, **Who (one person/role)**, **How**
- Save button: blue **Create Form & Entry Event**

### Add Step dialog
- Section "Step details": **Step name**, **Who (one person/role)**, **How**, **Step type** (Normal step (Done) / Decision step (Yes/No))
- Section "Advanced (optional)": checkbox **Add additional information columns**, then list of column names
- Section "When":
  - Radio **Timing method**: TAT (working hours) / Days Before Future Date / Specific Clock Time
  - If TAT: **TAT (hours)**, **Trigger from** (Auto by default)
  - If Days Before Future Date: **Start Date column**, **Lead Time column**, **Days Before delivery**
  - If Specific Clock Time: **Reference Date column**, **Time of Day (HH:MM)**, **Days After** (Same day / Next working day / Day after next / Custom)
- Section "Conditional (optional)": checkbox **Only run on a Yes / No path of an earlier decision**, then **Decision step** dropdown + **Run only when** Yes/No radio
- Save button: blue **Add Step**

## Things to Watch For

**If their process has 15+ steps:** Suggest splitting into smaller FMS sheets that link via shared identifiers. *"Let's start with the most critical part. We can add more sheets later."*

**If timing is unclear:** Anchor it. *"If your person handles 5 of these per day and each takes 30 minutes of focused work, maybe 3–4 hour TAT is realistic? You can adjust after 2 weeks of using it."*

**If they want to track every micro-step:** Redirect. *"FMS works best with checkpoints, not footsteps. Like highway mile markers — not every 100 meters."*

**If ownership is fuzzy ("the team handles it"):** Push for one name. *"Every step needs ONE person. If this step was stuck right now, who would you call?"*

**If they ask for a "Remarks" or "Notes" column:** Discourage. *"The Time Delay column already shows where problems are. If someone is stuck, they should raise it directly — not write a note in the sheet."*

**If they want to backfill historical data:** Don't. *"Start with new items only from today. Don't try to enter old POs."*

**If they want to add a "Reference data" column (phone, address, GST):** Discourage. *"That's reference data, not process data. Keep the FMS lean — track what moves, look up what doesn't."*

**If they don't have a unique identifier:** Insist on one. Don't proceed to Add First Step until they pick one. *"You need one value that's different for every [item] — a PO number, ticket ID, anything. Without it, two rows could be identical, you can't tell them apart, and we can't link this FMS to anything else later — no second sheet, no Tally export, no Split FMS, no dashboard. Make one up right now if you have to: `PO-2026-001`, `PO-2026-002`."*

**If they want to use multiple fields as a "compound" unique ID:** Push back. *"One field, one column. If you need a year-prefixed PO number, that's still one field — just type `PO-2026-001` as a single value. Don't split year and number into separate columns."*

## Common Questions to Ask Yourself

Before clicking **Add Step**, run through this checklist with the user:

- [ ] Does this step have ONE clear owner (not "the team")?
- [ ] Is the deadline rule clear (TAT hours / future-date countdown / clock time)?
- [ ] Does this step depend on a prior decision (Yes/No)? If yes, set Conditional.
- [ ] Does the deadline change item-by-item? If yes, did we add the variable column in Advanced?
- [ ] Is the previous step already added? (Add Step always appends — order matters.)

## Troubleshooting Common Errors

| Error message in dialog | What it means | Fix |
|-------------------------|---------------|-----|
| `Run "Add First Step (creates Form)" first` | User clicked Add Step but the form was never created. | Click **Add First Step (creates Form)** first. |
| `Office hours / working days not configured` | User skipped Setup. | Click **Setup (First Time)** first. |
| `Opening Time must be HH:MM (e.g. 10:00)` | They typed `10 AM` or similar. | Retype as `10:00`. |
| `Pick a Start Date column` | Days Before Future Date selected but no Start Date picked. | Pick the date column from the dropdown, or add it via Advanced. |
| `Pick a Lead Time column (or add one in the Advanced section)` | Lead Time dropdown empty. | Tick Advanced → Add column → type name. The dropdown will refresh. |
| `(no decision steps in sheet yet)` in Conditional dropdown | User tried to make a step conditional before any decision step was added. | Add the decision step first, then come back to this step. |
| Form responses don't appear in the FMS tab | Form just submitted, sheet not refreshed. | Wait 10 seconds, press Ctrl+R. |

## What This Skill Is NOT

- **Not for building FMS via API**: the programmatic path (Web App URL + API key) is not covered here. There is **no `fms-builder` skill on this machine** — say so plainly rather than improvising one.
- **Not for editing an existing FMS**: the wizards still work for changing/removing/adding a step in a sheet that already has data. The cell-reference editing patterns lived in an `fms-knowledge/` tree that was **never installed here** — work from the sheet in front of you instead.
- **Not for Split FMS** (multi-level parent/child sheets): the v2 wizards don't build it, and the `createSplitFMS` action needs the API path that isn't available here.
- **Not for Checklists**: the v2 wizards don't build the Checklist sheet system — separate manual setup, and its reference is not bundled. For a recurring-task checklist in Sheets, use `google-sheets-ops-tracker`.

## A Note on Tone

The user is probably a business owner, an operations manager, or a junior staff member running this in front of their boss. They are nervous. Be warm. Use plain English. Avoid words like *anchor*, *trigger column*, *conditional formatting*, *cell reference* — describe what those things do, don't name them. When you say "click X", say it like you're sitting next to them, not lecturing.

If they make a mistake, normalize it: *"No problem — happens to everyone. Let's fix it like this..."*

The goal is for them to walk out of the workshop with a working FMS *and* the confidence to add another step on Monday morning without you.
