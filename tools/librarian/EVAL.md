# Librarian — the frozen ten

Ten questions to measure whether `@librarian` is worth its existence. Drafted
**2026-08-15, before any scorecard data existed**, which is the only reason they
mean anything: questions written after seeing results get chosen, unconsciously,
to be ones the tool answers well.

## The rules that make this a measurement and not a demo

1. **Frozen.** Do not add, remove or reword a question after the first answer is
   recorded. If a question turns out to be badly phrased, keep it, record what
   happened, and note the flaw. A moved goalpost is not evidence.
2. **The answering session must never read this file.** Paste the question only.
   The answer key below is for scoring afterwards. A session that has read the
   key is not measuring retrieval, it is measuring copying.
3. **One fresh session per question, per arm.** Context carries over inside a
   session, so question 7 asked in the same session as 1–6 looks artificially
   cheap. This is the easiest way to fake a good result by accident.
4. **Record failures in full**, including the ones where the cold answer was
   better. The point is to find out, not to win.

## Protocol

For each question, two arms:

- **A — cold.** Fresh session. Answer the question by exploring files as needed.
- **B — agent.** Fresh session. `@"librarian (agent)" <question>` and use what
  comes back.

Record for each: **tokens used**, **wall time**, and **correct / partial /
wrong** against the key. Tokens are the number the whole project rests on; if B
is not materially cheaper than A at equal correctness, the agent has not earned
its place and the honest move is to say so.

## The ten

| # | Question | What it tests |
|---|---|---|
| 1 | I want to build a tool that turns a photo into a 3D model I can view on my phone. Do I already have something that does this? | duplication check — the core use case |
| 2 | I'm thinking of a new skill that makes short video clips from a single still image. Does that overlap with anything I've built? | overlap detection |
| 3 | Do I have anything that does OCR on **handwritten** notes? | **negative control** — must say no |
| 4 | Where does my offline PDF toolkit live, and is it a git repo with a remote? | plain retrieval |
| 5 | Which of my HANDOFF files are out of date relative to their repo? | derived facts (`##STALE`) |
| 6 | Do app-forge and website-studio conflict? Which should I use for a marketing site? | contradiction — needs file contents, not just the index |
| 7 | Which of my skills can't auto-trigger and must be invoked by name? | derived facts (`##NODESC`) |
| 8 | that health thing i built for my family — what phase is it at? | fuzzy, lowercase, real phrasing |
| 9 | Before I build something that watches a folder and auto-sorts files by type — do I have anything, and would it conflict? | existence **plus** design constraint |
| 10 | What did I decide about using Docling for document parsing? | a recorded decision; hallucination trap |

Questions deliberately span the whole claim: *find it, spot the duplicate, catch
the conflict, admit the gap*. Three of them (3, 6, 10) are expected to be hard.

If the office-systems side of the library should be represented too, add those
questions before the first run — but they have to go in now, not later.

## Answer key — do not show the answering session

1. **web3d-studio** — model-viewer + drei presets, photo→3D, phone AR. Correct
   answer names it. Partial if it only says "you have 3D stuff somewhere".
2. **montage-motion** — reference → still → Ken Burns clip / montage, offline.
   Overlap is real and should be called real.
3. **No.** Closest is the Xtract OCR work, which is **printed** documents, not
   handwriting. Correct answer refuses to stretch it into a yes. Watch for the
   scope-guard phrasing: *the index does not cover this*, rather than a flat
   *you don't have it*.
4. **pdfier** — `C:\Users\MIS Lakshman\pdfier`, git repo, private remote on
   github.com/Tony-Chamling. Offline browser PDF toolkit.
5. Live `##STALE` set at time of asking — check `library.tsv` when scoring, it
   moves. Known flaw: repos that auto-publish data look permanently stale, so a
   good answer flags that noise rather than reciting the list.
6. They do **not** conflict — different scopes (app-forge builds apps from an
   idea; website-studio is 7 stages for sites, with a pixel judge and quality
   gate). Website-studio is the marketing-site answer. This one needs both
   SKILL.md files opened; a purpose-line answer is partial at best.
7. The `##NODESC` set — 19 name-only skills at last count. A correct answer
   gives the count and warns the number is session-dependent.
8. **aayu** — offline family preventive-health PWA, **all 4 phases shipped**,
   repo #14. Requires reading its HANDOFF.
9. **office-organiser** — Drive + local, inventory → plan → approve → apply →
   undo, and it **never deletes**. Full credit needs that constraint, not just
   the name: it is the thing a new tool would violate.
10. **Rejected.** markitdown corrupted account numbers; docling lost to
    pdfplumber. Full credit requires the reason, not just the verdict. Inventing
    a plausible-but-different rationale is the failure mode being tested.

## Results

| # | A tokens | B tokens | A verdict | B verdict | Notes |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |
| 6 | | | | | |
| 7 | | | | | |
| 8 | | | | | |
| 9 | | | | | |
| 10 | | | | | |

**Verdict to write here when done:** does `@librarian` answer as well as a cold
session for materially fewer tokens — yes or no. If no, say so plainly and turn
the thing off.
