# Google Sheets design reference

How to build operational sheets that look professional, behave correctly, and
survive the .xlsx → Google Sheets conversion. Read this before hand-building any
sheet structure that `build_tracker.py` doesn't already cover.

## Table of contents
1. The cross-compatibility constraint (most important)
2. Formula patterns that work in both Excel and Sheets
3. Number & date formatting (incl. Indian ₹ / lakh grouping)
4. Data validation (dropdowns)
5. Conditional formatting
6. Layout & polish
7. Dashboard / KPI patterns

---

## 1. The cross-compatibility constraint

We build the sheet as an `.xlsx` with openpyxl, verify it with LibreOffice
(`recalc.py`), then the user uploads it and Google converts it. That pipeline
means **every formula must exist in Excel, LibreOffice, AND Google Sheets.**

Functions that are **Google-Sheets-only** will throw `#NAME?` in the recalc
check and may show as errors until the file is opened in Sheets. **Do not write
these into cells:**

- `QUERY`, `ARRAYFORMULA`, `FILTER` (Sheets semantics differ), `SORTN`
- `SPARKLINE`, `GOOGLEFINANCE`, `GOOGLETRANSLATE`
- `IMPORTRANGE`, `IMPORTHTML`, `IMPORTDATA`, `IMPORTXML`
- `FLATTEN`, `SPLIT` (Sheets variant), `JOIN` (use `TEXTJOIN`)

If the user genuinely needs that power (e.g. a live `QUERY` dashboard), deliver
it one of two ways:
- **Apps Script** writes the values into plain cells on a trigger (preferred —
  fully controllable, survives everything), or
- a short **"add after import"** note telling the user to paste the Google-only
  formula into one cell once the sheet is live.

Everything in `build_tracker.py` already obeys this. When you extend it, stay
inside the shared-function set below.

---

## 2. Formula patterns (safe in all three engines)

These all behave identically in Excel, LibreOffice, and Google Sheets:

| Need | Pattern |
|------|---------|
| Count by status | `=COUNTIF(Daily!$F$5:$F$54,"Completed")` |
| Count with 2+ conditions | `=COUNTIFS(rng1,crit1,rng2,crit2)` |
| Sum penalty of overdue rows | `=SUMIFS(Monthly!$M$5:$M$54,Monthly!$L$5:$L$54,"YES")` |
| Days to deadline | `=IF($H5="Completed","✓ Done",IF($F5="","",$F5-TODAY()))` |
| Overdue flag | `=IF(AND($H5<>"Completed",$F5<>"",TODAY()>$F5),"YES","NO")` |
| Safe division | `=IFERROR(numerator/denominator,0)` |
| Month-end (handles Feb) | `=EOMONTH(TODAY(),0)` → last day of this month |
| Working deadline from cut-off day | `=MIN(DATE(YEAR(TODAY()),MONTH(TODAY()),$cutoff),EOMONTH(TODAY(),0))` |
| Live office-hours flag | see §7 |
| Text bar chart | `=REPT("█",ROUND(share*50,0))` |
| Multi-branch | `=IFS(cond1,val1,cond2,val2,TRUE,default)` |

**Keep assumptions in cells, reference them** — e.g. the cut-off day lives in one
input cell and every deadline formula points at it, so the user changes one
number instead of editing 50 formulas.

**Dates are serial numbers.** `deadline - TODAY()` returns an integer count of
days. Format that column as `General` or `0`, not as a date, or it will render
the count as a date.

---

## 3. Number & date formatting

- **Rupees (safe everywhere):** `"₹"#,##0`
- **Indian lakh/crore grouping** (Sheets honours this; LibreOffice mostly does;
  use only if the user specifically wants 1,00,000-style grouping):
  `[>=10000000]"₹"#,##,##,##0;[>=100000]"₹"#,##,##0;"₹"#,##0`
- **Dates:** `dd-mmm-yyyy` (e.g. 15-Jun-2026) reads unambiguously for both
  DD/MM and MM/DD audiences — prefer it over numeric date formats.
- **Timestamps:** `dd-mmm hh:mm` or `dd-mmm-yyyy hh:mm`.
- **Percentages:** `0.0%` (one decimal).
- **Zeros to dashes** (cleaner financial look): `"₹"#,##0;("₹"#,##0);"-"`

Set fonts explicitly (`Calibri` or `Arial`); an unset font converts to whatever
the user's default is and can look inconsistent.

---

## 4. Data validation (dropdowns)

Excel list-validation converts to Google Sheets dropdown chips automatically.

```python
from openpyxl.worksheet.datavalidation import DataValidation
dv = DataValidation(type="list",
                    formula1='"Not Started,In Progress,Completed,Blocked,Overdue"',
                    allow_blank=True, showDropDown=False)   # showDropDown=False => arrow SHOWS
ws.add_data_validation(dv)
dv.add("F5:F54")
```

- `showDropDown=False` is not a typo — in the OOXML spec the flag is inverted, so
  `False` makes the dropdown arrow visible. (openpyxl quirk.)
- Inline lists are limited to ~255 chars. For longer lists (departments, owners),
  point at a range on the Settings sheet: `formula1='=Settings!$A$14:$A$18'`.

---

## 5. Conditional formatting

Both `CellIsRule` (compare a cell to a value) and `FormulaRule` (arbitrary
formula) convert to Google Sheets rules.

```python
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import PatternFill, Font

# colour a Status cell by value
ws.conditional_formatting.add("F5:F54", CellIsRule(
    operator="equal", formula=['"Completed"'],
    fill=PatternFill("solid", fgColor="C6EFCE"),
    font=Font(color="006100", bold=True)))

# flag a penalty cell only when the row is overdue (relative ref, no $ on row)
ws.conditional_formatting.add("M5:M54", FormulaRule(
    formula=['AND($L5="YES",$M5>0)'],
    fill=PatternFill("solid", fgColor="FFC7CE"),
    font=Font(color="9C0006", bold=True)))

# zebra striping
ws.conditional_formatting.add("A5:N54", FormulaRule(
    formula=["ISEVEN(ROW())"], fill=PatternFill("solid", fgColor="F4F6F8")))
```

In `FormulaRule`, anchor columns with `$` but leave the row relative (`$L5`) so
the rule walks down each row correctly.

---

## 6. Layout & polish

- **Title band** on row 1 (merged, dark fill, white bold). Reserve rows 2–3 for
  a meta band (reset timestamp, cut-off input) so headers land on a fixed row.
- **Freeze** the header row and the first 1–2 identifier columns:
  `ws.freeze_panes = ws.cell(row=5, column=3)`.
- **Tab colours** per sheet: `ws.sheet_properties.tabColor = "3498DB"`.
- **Hide gridlines** on dashboard/guide sheets: `ws.sheet_view.showGridLines = False`.
- **Borders** a light grey (`D0D7DE`) read as cleaner than black.
- Wrap header text; set generous column widths for the Task column.

---

## 7. Dashboard / KPI patterns

- **KPI card** = a label cell (coloured fill, white bold) with a large-font value
  cell beneath it carrying the formula. Cross-sheet `COUNTIF`/`SUMIFS` feed them.
- **Live office-hours indicator (Mon–Sat 09:00–19:00):**
  ```
  =IF(AND(WEEKDAY(NOW(),2)<=6,(NOW()-INT(NOW()))>=TIME(9,0,0),
          (NOW()-INT(NOW()))<TIME(19,0,0)),"🟢 OPEN","🔴 CLOSED")
  ```
  `WEEKDAY(NOW(),2)` returns 1=Mon … 7=Sun, so `<=6` is Mon–Sat. `NOW()-INT(NOW())`
  is the time-of-day fraction.
- **Penalty exposure** = `SUMIFS(penalty_col, overdue_col, "YES")` per cadence,
  summed. Anchor it to the formula-driven Overdue? column, not to anyone manually
  setting Status = Overdue, so it's always truthful.
- **Text-bar visualisation** with `REPT("█", ...)` avoids needing a real chart and
  survives conversion perfectly. Real charts can be added in Sheets afterwards.
