---
name: process-flowchart
description: Turn handwritten process notes, whiteboard photos, FMS screenshots or typed steps into clean flowcharts in an Excel workbook — real Excel flowchart shapes with arrows attached, one tab per process, A4-ready, checked by rendering every page. Use whenever the user sends photos of a process written on paper and says flowchart, flow, "chart this", "make a flow of this", process map, or sends more notes to add to a flowchart set, even if they only say "analyze this" or "another one". Do NOT use for a Word explainer of a process (process-doc), for building an FMS in the BMP template (fms-walkthrough), or for a data spreadsheet (xlsx).
---

# Process Flowchart

Staff write their processes on paper; this skill turns each page into a flowchart people can
print, pin up and edit. The value is in two places: **reading the note faithfully** (and saying
plainly where you had to guess), and **proving the chart looks right** before it is sent. The
drawing itself is a script.

Output is an `.xlsx` where every box is a real Excel flowchart shape and every arrow is a
connector glued to its boxes — move a box and its arrows follow. That only exists in Excel:
**Google Sheets drops Excel shapes on import**, so say so once when you deliver.

## Workflow

### 1. Read the notes

Transcribe each page in order before designing anything. Things these notes do:

- **Side notes** such as `WHO → name`, `HOW → …`, `WHEN → …` — they describe the step they sit
  beside (or the whole process). Put Who in the subtitle, When in the Start box.
- **Crossed-out words** — drop them. Mention it only if the correction changes meaning.
- **"P.T.O."** or a sentence cut off at the bottom — there is a back page you don't have. Chart
  the front, label the subtitle "front page only", and ask for the back.
- **Two pages, "it's one process"** — find the join (the last box of one page, the first of the
  other) and say which order you chose.
- **A timing line in the middle** ("we check every 1st, 3rd & 4th week") is usually *when the
  whole thing runs* — it belongs in Start, not as a step.
- **Branch arrows** that fan out from one line are either a decision (the note says *if*, *once
  approved*, *if none then ok*) or parallel work (two things both happen). Don't turn parallel
  work into a decision.

### 2. Choose each box's kind

| kind | shape | use for |
|---|---|---|
| `term` | navy pill | Start / End. Start's detail line = trigger or schedule |
| `step` | blue rectangle | an action |
| `decision` | amber diamond | a yes/no or which-case question |
| `case` | amber rectangle | the named cases under a multi-way decision |
| `final` | green rounded | the last action of a branch |
| `parallel` | grey dashed | side work done alongside, going nowhere after |

Keep the person's words where they are clear; tidy grammar, not meaning. One action per box —
but a checkpoint that is one sitting on one screen (seller, purchaser, identifier details) can
be one box with a detail line.

### 3. Fill gaps honestly

Notes leave out the unhappy path: what if the approver says no, what if the balance is fine,
what if the record doesn't match. Fill the gap with the most likely answer so the chart is
usable, write **"(assumed)"** on that part of the chart, and list it in your reply. Never invent
a name, an amount, a deadline or a system that isn't on the page — ask instead. The user has
said "do it as per your understanding" before; that licenses sensible gap-filling, not invention.

### 4. Write the spec

One JSON object per chart — format in [references/spec-format.md](references/spec-format.md),
coordinates from the fixed grid in [references/layout-grid.md](references/layout-grid.md).
Read the grid before placing anything: each pattern there (side End, loop back, split and
rejoin, three-way) exists because an improvised layout failed in a real render.
[assets/examples.json](assets/examples.json) has three worked charts to copy from.

If the user pastes a spec that already carries `"spec_version": "coords-v1"`, it came from the
**Flow Scribe** Gemini Gem (`D:\Download\GEM-flow-scribe.md`) — the phone-side front end that
reads the photo and asks the gap questions while the note's author is still in the room. Steps
1–3 are already done; the transcript and the "(assumed)" list come with it. Check its
coordinates against the grid yourself — nothing validated them on the phone — then go to
step 5. That Gem inlines a copy of this spec format, so if the format changes here, change it
there too or the pasted specs go quietly wrong.

### 5. Check, build, look

```
python scripts/build_flowcharts.py OUT.xlsx PREVIEW_DIR spec.json [more.json ...]
```

- It **checks the spec first** and draws nothing if a box overlaps another, text won't fit
  its shape, an arrow would run through a box (it predicts the route Excel will draw), an
  arrow names a missing box, a decision has one way out, a box is off the page, or the chart
  is too tall for one A4 page. Fix what it names. `--check-only` runs just this.
- It then draws in a hidden Excel, saves, exports a PDF, writes one PNG per tab to
  PREVIEW_DIR, and re-reads the saved file to prove every arrow is attached at both ends.
- `RESULT: PASS` means the file is structurally right, **not** that it looks right. Open and
  look at every PNG. The checks cannot see an arrow that routes through a box, a label that
  sits away from its line, or a chart that reads wrong — those were today's real defects, and
  only looking caught them. Fix the spec and rebuild.
- It refuses to overwrite. If you are replacing your *own* unsent draft, delete it and rebuild;
  a file the user already has is theirs — new name, or ask first. Deletions of user files go
  to the Recycle Bin, never permanent.

### 6. Deliver

- Save to the user's Downloads. On this PC that is `D:\Download` (`~\Downloads` does not exist).
- One workbook per batch of notes, one tab per process. Never edit a delivered workbook in
  place; build a new one and offer to merge sets.
- Send the file (attach), then reply with: one line per chart tracing its path; **"Please
  check"** — every reading you weren't sure of and every "(assumed)" part; the Google Sheets
  caveat once. No long explanation of how it was built.
- If the user asks for plain text, give a fenced `text` block with no markdown inside.

## Gotchas this skill already paid for

- A decision's **No** path must not run back down the page to the bottom End — the connector
  cuts through every box on the way. Give it its own End beside the diamond.
- A Start/End pill with a detail line needs **h 44**; at h 36 the second line silently vanished.
- Notes in **Bengali or Hindi** are fine — keep the user's script. Box text is Arial with Nirmala
  UI as the complex-script font; with Arial alone, Bengali boxes rendered blank while every check
  said PASS. If you ever change fonts, render a Bengali chart before trusting it.
- `TextRange2.Characters(a, b)` fails under pywin32 late binding; the script calls the property
  through `_oleobj_.Invoke`. Don't "simplify" it back.
- If the script crashes mid-draw, a hidden `EXCEL.EXE … /automation -Embedding` can stay
  running. Find it by that command line (the user's own Excel has no `/automation`) and stop
  only that one.
- Excel's PDF export works with the screen locked; clipboard picture copies do not.
- **Excel needs a reachable Windows default printer** to set pages and export the preview.
  The user's default is an office network printer, so away from the office page setup fails
  and the PDF export **hangs forever**. The script probes first and exits 4 with the fix in
  under 20s. Never work around it with `xl.ActivePrinter` — that silently changes the user's
  Windows default printer. Tell the user; switching the default is their call.

## Related

| Job | Use |
|---|---|
| Word explainer of a process for staff/auditors | `process-doc` |
| Build the process as an FMS in the BMP template | `fms-walkthrough` |
| A spreadsheet of data | `xlsx` |

**Next version:** automatic layout (no coordinates in the spec) is proven feasible with elkjs —
see [references/auto-layout-v2.md](references/auto-layout-v2.md) before starting on it.
