# KPI rules — read before writing any score

The live VKSG MIS (seven per-person sheets, IMPORTRANGE + QUERY) was wrong in
**both directions**: it flattered one week and condemned the next, and nobody
could act on either number. Each rule below fixes one measured defect.
Reference implementation: `scoreWeek_`, `computeScores`, `writeMisFeed` in
`assets/reference/Code.gs`.

| # | Rule | The defect it fixes (measured on 12,265 live rows) |
|---|---|---|
| 1 | **Read every row.** If a formula feeds a tab, grow the grid, write plain values, read back and assert the count landed. | `DATA` was `=Master!G1:G12266` spilling into a 1000-row grid → the KPI scored **8.1%** of the checklist, and that slice was 69% one person (real share 19%). |
| 2 | **Week = [Monday 00:00, next Monday 00:00)** — inclusive start, exclusive end. | `Col1 > Monday` (strict) dropped every Monday: 2,149 rows; week of 7-Sep returned 204, truth 245. |
| 3 | **On-time ÷ PLANNED**, not ÷ completed (standard OTD). | Plan 20, do 1 on time → old score 100%. Doing less scored better. |
| 4 | **Score a task in the week it was PLANNED, whenever it finished.** | `Actual < weekEnd` meant late work never landed in any week, ever. |
| 5 | **Compare day to day**, not datetime to date. | Planned is midnight in 259/259 rows, Actual never is → `Actual <= Planned` called same-day work late: 146 of 259 misclassified; everyone read `-100` every week. |
| 6 | **Zero planned = a defined value** (100), range 0–100, up is good. | `-50` on a KPI named "% work not done"; `#DIV/0!` because `QUERY count` returns 0, not "". |
| 7 | **RAG on the WORSE of % done and % on time.** | Vivek, week of 17-Aug: 6 planned, 6 done, 0 on time → scored Green. Two KRAs need one light that honours both. |
| 8 | **Group by email, label with the name.** | A spelling fix split one person into two buckets. |
| 9 | **Write plain values to one tab** (`Scores Computed`); point Looker at it. | Seven files × fourteen formulas to maintain, each carrying the same bugs. |

## Prove a score the way VKSG did

- **Predict blind first.** Compute the expected rows from the export in a
  separate pass (Python), *then* run. VKSG predicted 20 rows → 20 came back; 13
  of 20 matched exactly; the 7 that differed were all in the still-running
  week and moved the right way, with `done + open = planned` holding throughout.
- **Positive control**: reproduce the OLD bug in the test (strict `>` returns
  204) so the new number (245) means something.
- **Measure runtime in real Apps Script** (33 s), not locally (74 ms).
- **Test against a copy WITH real completions.** An older sandbox copy had
  almost none, so every score read 0/Red — and a stale `Scores Computed` tab
  in the wrong workbook looked like a broken engine. Check which workbook a
  tab is in before concluding anything.
