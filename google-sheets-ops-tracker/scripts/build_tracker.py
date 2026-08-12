#!/usr/bin/env python3
"""
build_tracker.py — Generate a professional, multi-sheet operations checklist /
recurring-task tracker as an .xlsx that converts cleanly to Google Sheets.

This is a STARTING POINT, not a black box. Adapt it to the user's actual
operation:
  - Edit STATUS_OPTIONS, CURRENCY_FMT, the COLUMNS specs, and SAMPLE_* tasks.
  - Add or remove cadence sheets (a "cadence" = Daily / Monthly / Quarterly /
    Annual, or anything else with its own reset rhythm).
  - Keep the column layout in sync with assets/apps_script_template.gs — the
    Apps Script keys off Status column position and the data-start row. The
    SHEET_LAYOUT dict at the bottom is the single source of truth shared by
    both; if you move Status, update the .gs CONFIG to match.

Hard rules (see references/sheets_design.md for the why):
  - Use ONLY formulas that exist in BOTH Excel and Google Sheets. Google-only
    functions (QUERY, ARRAYFORMULA, SPARKLINE, GOOGLEFINANCE, IMPORTRANGE) break
    the LibreOffice recalc check and may show errors before the sheet is opened
    in Google Sheets. Deliver any Google-only magic via Apps Script instead.
  - Deliver ZERO formula errors. After running this, verify with the xlsx
    skill's recalc:  python /mnt/skills/public/xlsx/scripts/recalc.py <file>.xlsx

Run:  python build_tracker.py [output_path.xlsx]
"""

import sys
from datetime import date, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule, FormulaRule

# ----------------------------------------------------------------------------
# Tunable settings — change these first when adapting the skill.
# ----------------------------------------------------------------------------
FONT_NAME = "Calibri"               # clean, converts well; Arial also fine
CURRENCY_FMT = u'"\u20b9"#,##0'     # ₹ rupee. For Indian lakh grouping see
                                    # references/sheets_design.md.
STATUS_OPTIONS = ["Not Started", "In Progress", "Completed", "Blocked", "Overdue"]
PRIORITY_OPTIONS = ["High", "Medium", "Low"]
HEADER_ROW = 4                       # title band rows 1-3, headers on row 4
DATA_START = 5                       # first data row
DATA_ROWS = 50                       # pre-filled formula rows per cadence sheet
OFFICE_OPEN_H = 9                    # 09:00
OFFICE_CLOSE_H = 19                  # 19:00
OFFICE_DAYS = "Mon-Sat"             # informational; logic is in formulas/.gs

# ----------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------
NAVY   = "1F3A5F"   # title bars
SLATE  = "33475B"   # header row
INPUT  = "FFF2CC"   # yellow = user input cells
GREEN  = "C6EFCE"; GREEN_T = "006100"
YELLOW = "FFEB9C"; YELLOW_T = "9C6500"
RED    = "FFC7CE"; RED_T = "9C0006"
ORANGE = "FCE4D6"; ORANGE_T = "C55A11"
GREY   = "E7E6E6"; GREY_T = "3F3F3F"
ZEBRA  = "F4F6F8"  # alt row banding
WHITE  = "FFFFFF"

THIN = Side(style="thin", color="D0D7DE")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_title(ws, text, last_col, color=NAVY):
    """Merged title bar across row 1, with a subtitle line on row 2 area kept free."""
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    c = ws.cell(row=1, column=1, value=text)
    c.font = Font(name=FONT_NAME, size=15, bold=True, color=WHITE)
    c.fill = PatternFill("solid", fgColor=color)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30


def style_headers(ws, headers, row=HEADER_ROW):
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(name=FONT_NAME, size=10, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=SLATE)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
    ws.row_dimensions[row].height = 30
    ws.freeze_panes = ws.cell(row=row + 1, column=3)  # freeze header + first 2 cols


def set_widths(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def list_validation(ws, col_letter, options, first=DATA_START, last=None):
    last = last or (DATA_START + DATA_ROWS - 1)
    dv = DataValidation(type="list",
                        formula1='"' + ",".join(options) + '"',
                        allow_blank=True, showDropDown=False)
    ws.add_data_validation(dv)
    dv.add(f"{col_letter}{first}:{col_letter}{last}")


def status_formatting(ws, col_letter, first=DATA_START, last=None):
    """Colour the Status cell by its value."""
    last = last or (DATA_START + DATA_ROWS - 1)
    rng = f"{col_letter}{first}:{col_letter}{last}"
    pairs = [("Completed", GREEN, GREEN_T), ("In Progress", YELLOW, YELLOW_T),
             ("Overdue", RED, RED_T), ("Blocked", ORANGE, ORANGE_T),
             ("Not Started", GREY, GREY_T)]
    for val, fill, txt in pairs:
        ws.conditional_formatting.add(rng, CellIsRule(
            operator="equal", formula=[f'"{val}"'],
            fill=PatternFill("solid", fgColor=fill),
            font=Font(name=FONT_NAME, color=txt, bold=True)))


def penalty_formatting(ws, penalty_col, overdue_col, first=DATA_START, last=None):
    """Bold-red the penalty when the row is overdue and penalty > 0."""
    last = last or (DATA_START + DATA_ROWS - 1)
    rng = f"{penalty_col}{first}:{penalty_col}{last}"
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=[f'AND(${overdue_col}{first}="YES",${penalty_col}{first}>0)'],
        fill=PatternFill("solid", fgColor=RED),
        font=Font(name=FONT_NAME, color=RED_T, bold=True)))


def zebra(ws, last_col, first=DATA_START, last=None):
    last = last or (DATA_START + DATA_ROWS - 1)
    last_letter = get_column_letter(last_col)
    rng = f"A{first}:{last_letter}{last}"
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=[f"ISEVEN(ROW())"],
        fill=PatternFill("solid", fgColor=ZEBRA)))


def apply_body_style(ws, last_col, first=DATA_START, last=None):
    last = last or (DATA_START + DATA_ROWS - 1)
    for r in range(first, last + 1):
        for cidx in range(1, last_col + 1):
            cell = ws.cell(row=r, column=cidx)
            cell.font = Font(name=FONT_NAME, size=10)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center")


# ----------------------------------------------------------------------------
# Cadence sheet builder
# ----------------------------------------------------------------------------
def build_cadence(wb, name, tab_color, columns, samples, reset_label,
                  cutoff=False):
    """
    columns: list of (header, width, key). Recognised keys:
      taskid, task, dept, owner, priority, duedate, deadline, daysleft,
      status, started, completed, updated, overdue, penalty, notes
    samples: list of dicts keyed by the column 'key' for the first few rows.
    """
    ws = wb.create_sheet(name)
    ws.sheet_properties.tabColor = tab_color
    last_col = len(columns)
    key_to_col = {c[2]: i + 1 for i, c in enumerate(columns)}

    style_title(ws, f"  {name.upper()} CHECKLIST", last_col)

    # meta band (row 2): reset timestamp written by Apps Script; optional cut-off
    ws.cell(row=2, column=1, value=reset_label).font = Font(
        name=FONT_NAME, size=9, italic=True, color=SLATE)
    ws.cell(row=2, column=2, value="(auto)").font = Font(
        name=FONT_NAME, size=9, color=GREY_T)
    if cutoff:
        cl = get_column_letter(key_to_col.get("deadline", 6) + 1)
        ws.cell(row=2, column=key_to_col.get("deadline", 6),
                value="Cut-off Day:").font = Font(name=FONT_NAME, size=9, bold=True)
        cc = ws.cell(row=2, column=key_to_col.get("deadline", 6) + 1, value=25)
        cc.fill = PatternFill("solid", fgColor=INPUT)
        cc.font = Font(name=FONT_NAME, size=9, bold=True)
        cc.alignment = Alignment(horizontal="center")
        ws.cell(row=3, column=1,
                value="Cut-off drives the working deadline for short months "
                      "via EOMONTH. Yellow cells are inputs.").font = Font(
            name=FONT_NAME, size=8, italic=True, color=GREY_T)

    style_headers(ws, [c[0] for c in columns])
    set_widths(ws, {get_column_letter(i + 1): c[1] for i, c in enumerate(columns)})
    apply_body_style(ws, last_col)
    zebra(ws, last_col)

    status_letter = get_column_letter(key_to_col["status"])
    list_validation(ws, status_letter, STATUS_OPTIONS)
    status_formatting(ws, status_letter)
    if "priority" in key_to_col:
        list_validation(ws, get_column_letter(key_to_col["priority"]), PRIORITY_OPTIONS)

    deadline_letter = get_column_letter(key_to_col["deadline"]) if "deadline" in key_to_col else None
    overdue_letter = get_column_letter(key_to_col["overdue"]) if "overdue" in key_to_col else None
    penalty_letter = get_column_letter(key_to_col["penalty"]) if "penalty" in key_to_col else None

    # fill formula columns for every data row; input columns blank except samples
    for r in range(DATA_START, DATA_START + DATA_ROWS):
        st = status_letter
        # Days Left -> counts down to the hard deadline
        if "daysleft" in key_to_col and deadline_letter:
            ws.cell(row=r, column=key_to_col["daysleft"]).value = (
                f'=IF(${st}{r}="Completed","\u2713 Done",'
                f'IF(${deadline_letter}{r}="","",${deadline_letter}{r}-TODAY()))')
        # Overdue? -> YES when past deadline and not completed
        if "overdue" in key_to_col and deadline_letter:
            ws.cell(row=r, column=key_to_col["overdue"]).value = (
                f'=IF(AND(${st}{r}<>"Completed",${deadline_letter}{r}<>"",'
                f'TODAY()>${deadline_letter}{r}),"YES","NO")')
        # number formats
        if "penalty" in key_to_col:
            ws.cell(row=r, column=key_to_col["penalty"]).number_format = CURRENCY_FMT
        for k in ("duedate", "deadline"):
            if k in key_to_col:
                ws.cell(row=r, column=key_to_col[k]).number_format = "dd-mmm-yyyy"
        for k in ("started", "completed", "updated"):
            if k in key_to_col:
                ws.cell(row=r, column=key_to_col[k]).number_format = "dd-mmm-yyyy hh:mm"

    # sample rows
    for idx, row_data in enumerate(samples):
        r = DATA_START + idx
        for key, val in row_data.items():
            if key in key_to_col:
                ws.cell(row=r, column=key_to_col[key]).value = val

    if penalty_letter and overdue_letter:
        penalty_formatting(ws, penalty_letter, overdue_letter)

    return ws


# ----------------------------------------------------------------------------
# Column specs per cadence  (header, width, key)
# ----------------------------------------------------------------------------
DAILY_COLS = [
    ("Task ID", 9, "taskid"), ("Task", 38, "task"), ("Department", 16, "dept"),
    ("Owner", 14, "owner"), ("Priority", 10, "priority"),
    ("Status", 14, "status"), ("Started At", 17, "started"),
    ("Completed At", 17, "completed"), ("Last Updated", 17, "updated"),
    ("Notes", 28, "notes"),
]
MONTHLY_COLS = [
    ("Task ID", 9, "taskid"), ("Task", 36, "task"), ("Department", 16, "dept"),
    ("Owner", 14, "owner"), ("Priority", 10, "priority"),
    ("Deadline", 13, "deadline"), ("Days Left", 10, "daysleft"),
    ("Status", 14, "status"), ("Started At", 17, "started"),
    ("Completed At", 17, "completed"), ("Last Updated", 17, "updated"),
    ("Overdue?", 9, "overdue"), ("Penalty (\u20b9)", 12, "penalty"),
    ("Notes", 26, "notes"),
]
LONG_COLS = [  # quarterly + annual: adds a soft Due Date before the hard Deadline
    ("Task ID", 9, "taskid"), ("Task", 34, "task"), ("Department", 16, "dept"),
    ("Owner", 14, "owner"), ("Priority", 10, "priority"),
    ("Due Date", 13, "duedate"), ("Deadline", 13, "deadline"),
    ("Days Left", 10, "daysleft"), ("Status", 14, "status"),
    ("Started At", 17, "started"), ("Completed At", 17, "completed"),
    ("Last Updated", 17, "updated"), ("Overdue?", 9, "overdue"),
    ("Penalty (\u20b9)", 12, "penalty"), ("Notes", 24, "notes"),
]

def _d(offset):
    """A real date `offset` days from today (samples demonstrate Days Left/Overdue)."""
    return date.today() + timedelta(days=offset)

# Daily resets every day, so no deadline/penalty — just a status spread.
DAILY_SAMPLES = [
    {"taskid": "D-01", "task": "Open security gate log & verify overnight entries",
     "dept": "Security", "owner": "Gate Supervisor", "priority": "High",
     "status": "Completed"},
    {"taskid": "D-02", "task": "Reconcile petty cash float against vouchers",
     "dept": "Accounts", "owner": "Cashier", "priority": "High",
     "status": "In Progress"},
    {"taskid": "D-03", "task": "Dispatch logistics run-sheet to drivers",
     "dept": "Logistics", "owner": "Dispatch Coord.", "priority": "Medium",
     "status": "Not Started"},
    {"taskid": "D-04", "task": "Backup yesterday's sales register to Drive",
     "dept": "MIS", "owner": "MIS Executive", "priority": "Medium",
     "status": "Completed"},
]
# M-02 is deliberately past its deadline + unfinished -> shows Overdue + ₹ exposure.
MONTHLY_SAMPLES = [
    {"taskid": "M-01", "task": "File GSTR-3B return", "dept": "Accounts",
     "owner": "Accountant", "priority": "High", "deadline": _d(8),
     "status": "In Progress", "penalty": 5000},
    {"taskid": "M-02", "task": "Deposit TDS for the month", "dept": "Accounts",
     "owner": "Accountant", "priority": "High", "deadline": _d(-3),
     "status": "Not Started", "penalty": 10000},
    {"taskid": "M-03", "task": "PF & ESI challan payment", "dept": "HR",
     "owner": "HR Manager", "priority": "High", "deadline": _d(12),
     "status": "Not Started", "penalty": 5000},
    {"taskid": "M-04", "task": "Preventive maintenance of equipment", "dept": "Ops",
     "owner": "Maintenance", "priority": "Medium", "deadline": _d(20),
     "status": "Completed", "penalty": 2000},
]
# Q-03 is overdue with ₹0 penalty -> shows overdue flag without monetary exposure.
QUARTERLY_SAMPLES = [
    {"taskid": "Q-01", "task": "File quarterly TDS return (Form 26Q)",
     "dept": "Accounts", "owner": "Accountant", "priority": "High",
     "duedate": _d(18), "deadline": _d(25), "status": "Not Started", "penalty": 10000},
    {"taskid": "Q-02", "task": "Advance tax computation & payment", "dept": "Finance",
     "owner": "CFO", "priority": "High", "duedate": _d(30), "deadline": _d(40),
     "status": "In Progress", "penalty": 15000},
    {"taskid": "Q-03", "task": "Physical inventory stock-count & reconciliation",
     "dept": "Stores", "owner": "Store Manager", "priority": "Medium",
     "duedate": _d(-12), "deadline": _d(-5), "status": "Not Started", "penalty": 0},
]
# A-04 is overdue + unfinished -> contributes to annual penalty exposure.
ANNUAL_SAMPLES = [
    {"taskid": "A-01", "task": "File income-tax return", "dept": "Finance",
     "owner": "CFO", "priority": "High", "duedate": _d(90), "deadline": _d(120),
     "status": "Not Started", "penalty": 25000},
    {"taskid": "A-02", "task": "Statutory audit completion", "dept": "Finance",
     "owner": "Auditor", "priority": "High", "duedate": _d(120), "deadline": _d(150),
     "status": "In Progress", "penalty": 50000},
    {"taskid": "A-03", "task": "Renew trade license & registrations", "dept": "Admin",
     "owner": "Admin Head", "priority": "High", "duedate": _d(45), "deadline": _d(60),
     "status": "Completed", "penalty": 10000},
    {"taskid": "A-04", "task": "Annual fire & safety NOC renewal", "dept": "Admin",
     "owner": "Facilities", "priority": "Medium", "duedate": _d(-20), "deadline": _d(-10),
     "status": "Not Started", "penalty": 5000},
]


# ----------------------------------------------------------------------------
# Dashboard, Activity Log, Settings, Setup Guide
# ----------------------------------------------------------------------------
def _kpi_card(ws, r, c, label, formula, fmt="0", accent=NAVY):
    lab = ws.cell(row=r, column=c, value=label)
    lab.font = Font(name=FONT_NAME, size=9, bold=True, color=WHITE)
    lab.fill = PatternFill("solid", fgColor=accent)
    lab.alignment = Alignment(horizontal="center", vertical="center")
    val = ws.cell(row=r + 1, column=c, value=formula)
    val.font = Font(name=FONT_NAME, size=20, bold=True, color=accent)
    val.fill = PatternFill("solid", fgColor=WHITE)
    val.alignment = Alignment(horizontal="center", vertical="center")
    val.number_format = fmt
    val.border = BORDER
    lab.border = BORDER


def build_dashboard(wb):
    ws = wb.create_sheet("Dashboard", 0)
    ws.sheet_properties.tabColor = NAVY
    ws.sheet_view.showGridLines = False
    style_title(ws, "  OPERATIONS DASHBOARD", 10)

    # live office-hours indicator (Mon-Sat 09:00-19:00)
    ws.cell(row=2, column=1, value="Office Status:").font = Font(
        name=FONT_NAME, size=10, bold=True)
    ind = ws.cell(row=2, column=2, value=(
        f'=IF(AND(WEEKDAY(NOW(),2)<=6,(NOW()-INT(NOW()))>=TIME({OFFICE_OPEN_H},0,0),'
        f'(NOW()-INT(NOW()))<TIME({OFFICE_CLOSE_H},0,0)),'
        f'"\U0001F7E2 OPEN","\U0001F534 CLOSED")'))
    ind.font = Font(name=FONT_NAME, size=11, bold=True)
    ws.cell(row=2, column=4, value=f"Hours: {OFFICE_DAYS} {OFFICE_OPEN_H:02d}:00-{OFFICE_CLOSE_H:02d}:00").font = Font(
        name=FONT_NAME, size=9, italic=True, color=GREY_T)
    ws.cell(row=2, column=8, value="Last refresh:").font = Font(
        name=FONT_NAME, size=9, color=GREY_T)
    nowc = ws.cell(row=2, column=9, value="=NOW()")
    nowc.number_format = "dd-mmm hh:mm"
    nowc.font = Font(name=FONT_NAME, size=9, color=GREY_T)

    # KPI cards row (counts of completed / open / overdue across cadences)
    d_rng = lambda sheet, col: f"{sheet}!${col}${DATA_START}:${col}${DATA_START+DATA_ROWS-1}"
    # status columns: Daily F, Monthly H, Quarterly/Annual I
    statc = {"Daily": "F", "Monthly": "H", "Quarterly": "I", "Annual": "I"}
    comp = "+".join(f'COUNTIF({d_rng(s,statc[s])},"Completed")' for s in statc)
    prog = "+".join(f'COUNTIF({d_rng(s,statc[s])},"In Progress")' for s in statc)
    over = "+".join(f'COUNTIF({d_rng(s,statc[s])},"Overdue")' for s in statc)
    block = "+".join(f'COUNTIF({d_rng(s,statc[s])},"Blocked")' for s in statc)
    total = "+".join(f'COUNTA({d_rng(s,"A")})' for s in statc)

    ws.row_dimensions[5].height = 18
    _kpi_card(ws, 5, 1, "TOTAL TASKS", f"={total}", accent=NAVY)
    _kpi_card(ws, 5, 3, "COMPLETED", f"={comp}", accent=GREEN_T)
    _kpi_card(ws, 5, 5, "IN PROGRESS", f"={prog}", accent=YELLOW_T)
    _kpi_card(ws, 5, 7, "OVERDUE", f"={over}", accent=RED_T)
    _kpi_card(ws, 5, 9, "BLOCKED", f"={block}", accent=ORANGE_T)

    # Penalty exposure banner
    ws.cell(row=9, column=1, value="PENALTY EXPOSURE (overdue items)").font = Font(
        name=FONT_NAME, size=11, bold=True, color=RED_T)
    # penalty cols: Monthly M (overdue L), Quarterly/Annual N (overdue M)
    mp = f'SUMIFS(Monthly!$M${DATA_START}:$M${DATA_START+DATA_ROWS-1},Monthly!$L${DATA_START}:$L${DATA_START+DATA_ROWS-1},"YES")'
    qp = f'SUMIFS(Quarterly!$N${DATA_START}:$N${DATA_START+DATA_ROWS-1},Quarterly!$M${DATA_START}:$M${DATA_START+DATA_ROWS-1},"YES")'
    ap = f'SUMIFS(Annual!$N${DATA_START}:$N${DATA_START+DATA_ROWS-1},Annual!$M${DATA_START}:$M${DATA_START+DATA_ROWS-1},"YES")'
    sched = (f'SUM(Monthly!$M${DATA_START}:$M${DATA_START+DATA_ROWS-1})'
             f'+SUM(Quarterly!$N${DATA_START}:$N${DATA_START+DATA_ROWS-1})'
             f'+SUM(Annual!$N${DATA_START}:$N${DATA_START+DATA_ROWS-1})')
    _kpi_card(ws, 10, 1, "TOTAL OVERDUE", f"={mp}+{qp}+{ap}", fmt=CURRENCY_FMT, accent=RED_T)
    _kpi_card(ws, 10, 3, "MONTHLY", f"={mp}", fmt=CURRENCY_FMT, accent=SLATE)
    _kpi_card(ws, 10, 5, "QUARTERLY", f"={qp}", fmt=CURRENCY_FMT, accent=SLATE)
    _kpi_card(ws, 10, 7, "ANNUAL", f"={ap}", fmt=CURRENCY_FMT, accent=SLATE)
    _kpi_card(ws, 10, 9, "AT-RISK %",
              f'=IFERROR(({mp}+{qp}+{ap})/({sched}),0)', fmt="0.0%", accent=NAVY)

    # Status breakdown with text-bar viz (REPT works in Excel & Sheets)
    ws.cell(row=14, column=1, value="STATUS BREAKDOWN (all cadences)").font = Font(
        name=FONT_NAME, size=11, bold=True, color=NAVY)
    hdrs = ["Status", "Count", "Share", "Visual"]
    for i, h in enumerate(hdrs, start=1):
        c = ws.cell(row=15, column=i, value=h)
        c.font = Font(name=FONT_NAME, size=9, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=SLATE)
        c.alignment = Alignment(horizontal="center")
        c.border = BORDER
    rowmap = [("Completed", GREEN_T), ("In Progress", YELLOW_T),
              ("Not Started", GREY_T), ("Blocked", ORANGE_T), ("Overdue", RED_T)]
    for j, (status, txt) in enumerate(rowmap):
        r = 16 + j
        cnt = "+".join(f'COUNTIF({d_rng(s,statc[s])},"{status}")' for s in statc)
        a = ws.cell(row=r, column=1, value=status)
        a.font = Font(name=FONT_NAME, size=10, bold=True, color=txt)
        b = ws.cell(row=r, column=2, value=f"={cnt}")
        b.alignment = Alignment(horizontal="center")
        c = ws.cell(row=r, column=3, value=f"=IFERROR(B{r}/$B$21,0)")
        c.number_format = "0.0%"; c.alignment = Alignment(horizontal="center")
        # bar: one block per 2%
        d = ws.cell(row=r, column=4,
                    value=f'=IFERROR(REPT("\u2588",ROUND(C{r}*50,0)),"")')
        d.font = Font(name=FONT_NAME, color=txt)
        for col in range(1, 5):
            ws.cell(row=r, column=col).border = BORDER
    tot = ws.cell(row=21, column=1, value="TOTAL")
    tot.font = Font(name=FONT_NAME, size=10, bold=True)
    tc = ws.cell(row=21, column=2, value="=SUM(B16:B20)")
    tc.font = Font(name=FONT_NAME, size=10, bold=True)
    tc.alignment = Alignment(horizontal="center")
    for col in range(1, 5):
        ws.cell(row=21, column=col).border = BORDER
        ws.cell(row=21, column=col).fill = PatternFill("solid", fgColor=GREY)

    set_widths(ws, {"A": 18, "B": 12, "C": 12, "D": 30, "E": 12,
                    "F": 12, "G": 14, "H": 12, "I": 16, "J": 6})
    return ws


def build_activity_log(wb):
    ws = wb.create_sheet("Activity Log")
    ws.sheet_properties.tabColor = "7F8C8D"
    style_title(ws, "  ACTIVITY LOG  (audit trail — written automatically)", 8, color="33475B")
    headers = ["Timestamp", "Sheet", "Task ID", "Field", "Old Value",
               "New Value", "Changed By", "Within Office Hours?"]
    style_headers(ws, headers, row=3)
    ws.freeze_panes = "A4"
    set_widths(ws, {"A": 19, "B": 13, "C": 10, "D": 14, "E": 18, "F": 18,
                    "G": 24, "H": 18})
    ws.cell(row=4, column=1,
            value="(rows appear here as staff change task statuses)").font = Font(
        name=FONT_NAME, size=9, italic=True, color=GREY_T)
    return ws


def build_settings(wb):
    ws = wb.create_sheet("Settings")
    ws.sheet_properties.tabColor = "95A5A6"
    style_title(ws, "  SETTINGS", 4, color="33475B")
    rows = [
        ("Parameter", "Value", "Notes"),
        ("Office Days", OFFICE_DAYS, "Used by office-hours indicator & log flag"),
        ("Office Open", f"{OFFICE_OPEN_H:02d}:00", "Working day starts"),
        ("Office Close", f"{OFFICE_CLOSE_H:02d}:00", "Working day ends"),
        ("Time Zone", "Asia/Kolkata", "Set the same in Apps Script project settings"),
        ("Digest Email", "you@company.com", "Where the daily summary is sent"),
        ("Currency", "INR (\u20b9)", "Penalty columns use this format"),
        ("Monthly Cut-off Day", 25, "Default working deadline within the month"),
    ]
    for i, (a, b, c) in enumerate(rows, start=3):
        bold = (i == 3)
        fill = SLATE if bold else None
        for j, v in enumerate((a, b, c), start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name=FONT_NAME, size=10, bold=bold,
                             color=(WHITE if bold else "000000"))
            if fill:
                cell.fill = PatternFill("solid", fgColor=fill)
            cell.border = BORDER
            if j == 2 and not bold:
                cell.fill = PatternFill("solid", fgColor=INPUT)

    ws.cell(row=13, column=1, value="Status options").font = Font(
        name=FONT_NAME, size=10, bold=True)
    for i, s in enumerate(STATUS_OPTIONS, start=14):
        ws.cell(row=i, column=1, value=s).font = Font(name=FONT_NAME, size=10)

    ws.cell(row=13, column=3, value="Holiday calendar (no auto-reset on these)").font = Font(
        name=FONT_NAME, size=10, bold=True)
    holidays = ["26-Jan  Republic Day", "15-Aug  Independence Day",
                "02-Oct  Gandhi Jayanti", "25-Dec  Christmas",
                "(add your regional holidays here)"]
    for i, h in enumerate(holidays, start=14):
        ws.cell(row=i, column=3, value=h).font = Font(name=FONT_NAME, size=9, color=GREY_T)

    set_widths(ws, {"A": 24, "B": 20, "C": 42})
    return ws


def build_setup_guide(wb):
    ws = wb.create_sheet("Setup Guide")
    ws.sheet_properties.tabColor = "2ECC71"
    ws.sheet_view.showGridLines = False
    style_title(ws, "  SETUP GUIDE — read me first", 2, color="1E8449")
    steps = [
        ("1. Convert to Google Sheets",
         "Upload this .xlsx to drive.google.com  ->  right-click  ->  Open with "
         "Google Sheets  ->  File  ->  Save as Google Sheets. Formulas, dropdowns, "
         "colours and frozen panes all carry over."),
        ("2. Add the automation",
         "In the new Google Sheet:  Extensions  ->  Apps Script. Delete any sample "
         "code, paste the entire apps_script_template.gs, and click Save."),
        ("3. Set the time zone",
         "Apps Script  ->  Project Settings (gear)  ->  set time zone to "
         "Asia/Kolkata so resets and timestamps fire at the right local time."),
        ("4. Turn it on",
         "Back in the editor, choose the function setupAllTriggers from the "
         "dropdown and click Run. Approve the permission prompt once. This installs "
         "the daily/monthly/quarterly/annual resets, the edit-timestamp trigger, the "
         "overdue marker and the daily email digest."),
        ("5. Configure",
         "Open the Settings tab and set your Digest Email, office hours and cut-off "
         "day. A custom menu (Checklist) appears in the menu bar for one-click "
         "force-reset, pause automation and send-digest-now."),
        ("Daily / Monthly / Quarterly / Annual",
         "Each cadence tab auto-clears its statuses on its own rhythm: Daily at "
         "midnight, Monthly on the 1st, Quarterly on 1 Jan/Apr/Jul/Oct, Annual on "
         "1 Jan. You never reset them by hand."),
        ("Adding tasks",
         "Type into the Task / Owner / Deadline columns. The grey formula columns "
         "(Days Left, Overdue?) and the timestamp columns fill themselves. Pick a "
         "Status from the dropdown to start the clock."),
    ]
    r = 3
    for title, body in steps:
        t = ws.cell(row=r, column=1, value=title)
        t.font = Font(name=FONT_NAME, size=11, bold=True, color="1E8449")
        ws.cell(row=r, column=2, value="").border = None
        r += 1
        bcell = ws.cell(row=r, column=1, value=body)
        bcell.font = Font(name=FONT_NAME, size=10)
        bcell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        ws.row_dimensions[r].height = 46
        r += 2
    set_widths(ws, {"A": 60, "B": 40})
    return ws


# ----------------------------------------------------------------------------
# Single source of truth shared with the Apps Script (keep in sync!)
# ----------------------------------------------------------------------------
SHEET_LAYOUT = {
    # sheet: (status_col_letter, started, completed, updated, data_start)
    "Daily":     ("F", "G", "H", "I", DATA_START),
    "Monthly":   ("H", "I", "J", "K", DATA_START),
    "Quarterly": ("I", "J", "K", "L", DATA_START),
    "Annual":    ("I", "J", "K", "L", DATA_START),
}


def main(out="Operations_Checklist.xlsx"):
    wb = Workbook()
    wb.remove(wb.active)  # drop default sheet

    build_dashboard(wb)  # inserted at index 0
    build_cadence(wb, "Daily", "3498DB", DAILY_COLS, DAILY_SAMPLES,
                  "Last Daily Reset:")
    build_cadence(wb, "Monthly", "9B59B6", MONTHLY_COLS, MONTHLY_SAMPLES,
                  "Last Monthly Reset:", cutoff=True)
    build_cadence(wb, "Quarterly", "E67E22", LONG_COLS, QUARTERLY_SAMPLES,
                  "Last Quarterly Reset:")
    build_cadence(wb, "Annual", "E74C3C", LONG_COLS, ANNUAL_SAMPLES,
                  "Last Annual Reset:")
    build_activity_log(wb)
    build_settings(wb)
    build_setup_guide(wb)

    # default font fallback on any stray cells
    wb.save(out)
    print(f"Saved {out}")
    print("Sheet layout (keep apps_script_template.gs CONFIG in sync):")
    for s, v in SHEET_LAYOUT.items():
        print(f"  {s:10s} status={v[0]} started={v[1]} completed={v[2]} "
              f"updated={v[3]} data_start={v[4]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "Operations_Checklist.xlsx")
