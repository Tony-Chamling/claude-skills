# -*- coding: utf-8 -*-
"""Build flowcharts as real Excel shapes with attached connectors (Excel COM), one tab per chart.

    python build_flowcharts.py OUT.xlsx PREVIEW_DIR spec.json [spec2.json ...] [--check-only]

Each spec file holds one chart object or {"charts": [...]} - schema in references/spec-format.md.
Order of work: validate every spec (no Excel opened if anything fails) -> draw in a hidden Excel ->
save -> export PDF -> render one PNG per tab into PREVIEW_DIR -> re-read the saved xlsx and count
shapes/connectors from the file itself. Exit code 0 only if every check passed.
"""
import json
import math
import os
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")

STYLE = {
    "term":     dict(shape=69, fill="1F3864", line="1F3864", text="FFFFFF", dash=False, label="Start / End"),
    "step":     dict(shape=61, fill="DEEBF7", line="2E75B6", text="1F3864", dash=False, label="Step"),
    "decision": dict(shape=63, fill="FFF2CC", line="BF9000", text="7F6000", dash=False, label="Decision"),
    "case":     dict(shape=61, fill="FFF2CC", line="BF9000", text="7F6000", dash=False, label="Case"),
    "final":    dict(shape=62, fill="E2EFDA", line="548235", text="375623", dash=False, label="Final step"),
    "parallel": dict(shape=62, fill="F2F2F2", line="7F7F7F", text="404040", dash=True,  label="Parallel task"),
}
SITE = {"top": 1, "left": 2, "bottom": 3, "right": 4}
LINE = "595959"
CANVAS_W = 640          # widest the grid goes; keeps a chart on one A4 page at a readable scale
TOP_MIN = 76            # title, subtitle and key row sit above this
BOTTOM_MAX = 960        # taller than this and the A4 page shrinks the text below readable - split it
LANE = 18               # Excel routes a same-side (right->right) elbow 18pt out from the further point;
                        # measured on two rendered charts, 2026-09-24


# ----------------------------------------------------------------------------- spec handling
def load_specs(paths):
    charts = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            print("ERROR cannot read spec %s: %s" % (p, e))
            print("RESULT: FAIL - fix the spec file; nothing was drawn")
            sys.exit(2)
        charts.extend(data["charts"] if isinstance(data, dict) and "charts" in data else
                      data if isinstance(data, list) else [data])
    return charts


def runs_of(node):
    """A node's text as [(text, bold, size)]: title bold 10pt, optional detail 9pt on its own line."""
    if node.get("runs"):
        return [(r[0], bool(r[1]), float(r[2])) for r in node["runs"]]
    runs = [(node["title"], True, 10.0)]
    if node.get("detail"):
        runs.append(("\r" + node["detail"], False, 9.0))
    return runs


def text_room(node):
    """Usable text width/height inside the shape - flowchart shapes keep text away from their edges."""
    w, h, kind = node["w"], node["h"], node["kind"]
    if kind == "decision":
        return w * 0.5, h * 0.5
    if kind == "term":
        return w * 0.9 - 12, h * 0.707 - 4
    return w - 12, h - 4


def text_needed(node, width):
    """Estimated height of the text when wrapped to `width`.

    Calibrated on rendered charts (2026-09-24): Arial averages ~0.50em per char (~0.55em bold);
    a line takes ~1.15x its font size. Known cases it must agree with: terminator h28 + 1 line
    fits; h36 + title/detail hid the detail line; h44 + title/detail fits.
    """
    need = 0.0
    paras, cur = [], []
    for text, bold, size in runs_of(node):
        parts = text.split("\r")
        for i, part in enumerate(parts):
            if i > 0:
                paras.append(cur)
                cur = []
            cur.append((part, bold, size))
    paras.append(cur)
    for para in paras:
        line_w = sum(len(t) * s * (0.55 if b else 0.50) for t, b, s in para)
        size = max((s for t, b, s in para), default=9.0)
        need += max(1, math.ceil(line_w / max(width, 1))) * size * 1.15
    return need + 2


def side_point(n, side):
    x, y, w, h = n["cx"], n["y"], n["w"], n["h"]
    return {"top": (x, y), "bottom": (x, y + h), "left": (x - w / 2.0, y + h / 2.0),
            "right": (x + w / 2.0, y + h / 2.0)}[side]


def predict_route(na, sa, nb, sb):
    """The polyline Excel's connector will take, for the side pairs this skill uses.

    Returns None for pairs whose routing we haven't measured - those are left to the PNG check.
    """
    a, b = side_point(na, sa), side_point(nb, sb)
    if (sa, sb) == ("bottom", "top"):
        if abs(a[0] - b[0]) < 0.5:
            return [a, b]
        mid = (a[1] + b[1]) / 2.0
        return [a, (a[0], mid), (b[0], mid), b]
    if sa in ("left", "right") and sb == "top":
        return [a, (b[0], a[1]), b]
    if sa == "bottom" and sb in ("left", "right"):
        return [a, (a[0], b[1]), b]
    if {sa, sb} == {"left", "right"}:
        if abs(a[1] - b[1]) < 0.5:
            return [a, b]
        mid = (a[0] + b[0]) / 2.0
        return [a, (mid, a[1]), (mid, b[1]), b]
    if sa == sb == "right":
        lane = max(a[0], b[0]) + LANE
        return [a, (lane, a[1]), (lane, b[1]), b]
    if sa == sb == "left":
        lane = min(a[0], b[0]) - LANE
        return [a, (lane, a[1]), (lane, b[1]), b]
    return None


def segment_hits(p, q, r):
    """Does the axis-aligned segment p-q pass through rectangle r (x, y, w, h)? Touching an edge doesn't count."""
    x1, x2 = min(p[0], q[0]), max(p[0], q[0])
    y1, y2 = min(p[1], q[1]), max(p[1], q[1])
    return x2 > r[0] + 1 and x1 < r[0] + r[2] - 1 and y2 > r[1] + 1 and y1 < r[1] + r[3] - 1


def boxes_overlap(a, b, gap=0):
    return (a[0] < b[0] + b[2] + gap and b[0] < a[0] + a[2] + gap and
            a[1] < b[1] + b[3] + gap and b[1] < a[1] + a[3] + gap)


def validate(chart):
    errors, warnings = [], []
    name = chart.get("sheet", "")
    tag = "[%s]" % name
    if not name or len(name) > 31 or re.search(r"[\[\]:*?/\\]", name):
        errors.append("%s sheet name must be 1-31 chars without []:*?/\\" % tag)
    ids = {}
    for n in chart.get("nodes", []):
        if n.get("id") in ids:
            errors.append("%s duplicate node id %r" % (tag, n.get("id")))
        ids[n.get("id")] = n
        if n.get("kind") not in STYLE:
            errors.append("%s node %s: kind %r is not one of %s" % (tag, n.get("id"), n.get("kind"), sorted(STYLE)))
            continue
        if not (n.get("title") or n.get("runs")):
            errors.append("%s node %s has no text" % (tag, n["id"]))
            continue
        missing = [k for k in ("cx", "y", "w", "h") if not isinstance(n.get(k), (int, float))]
        if missing:
            errors.append("%s node %s is missing number(s) %s" % (tag, n["id"], missing))
            n["kind"] = None
            continue
        left = n["cx"] - n["w"] / 2.0
        if left < 10 or n["cx"] + n["w"] / 2.0 > CANVAS_W:
            errors.append("%s node %s spills off the canvas (x %.0f-%.0f, allowed 10-%d)" % (
                tag, n["id"], left, n["cx"] + n["w"] / 2.0, CANVAS_W))
        if n["y"] < TOP_MIN:
            errors.append("%s node %s starts at y %s, above the title/key area (min %d)" % (tag, n["id"], n["y"], TOP_MIN))
        room_w, room_h = text_room(n)
        need = text_needed(n, room_w)
        if need > room_h:
            errors.append("%s node %s: text needs ~%.0fpt of height, the shape gives ~%.0fpt - make it taller "
                          "(a terminator with a detail line needs h 44)" % (tag, n["id"], need, room_h))
    nodes = [n for n in chart.get("nodes", []) if n.get("kind") in STYLE]
    rects = {n["id"]: (n["cx"] - n["w"] / 2.0, n["y"], n["w"], n["h"]) for n in nodes}
    bottom = max((n["y"] + n["h"] for n in nodes), default=0)
    if bottom > BOTTOM_MAX:
        errors.append("%s chart is %.0fpt tall (limit %d) - it would print too small on one A4 page; "
                      "split it into two charts (part 1 / part 2)" % (tag, bottom, BOTTOM_MAX))
    keys = list(rects)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if boxes_overlap(rects[keys[i]], rects[keys[j]], gap=8):
                errors.append("%s nodes %s and %s overlap or sit closer than 8pt" % (tag, keys[i], keys[j]))
    outgoing = {k: 0 for k in rects}
    incoming = {k: 0 for k in rects}
    for e in chart.get("edges", []):
        if len(e) != 4:
            errors.append("%s edge %r must be [from, side, to, side]" % (tag, e))
            continue
        a, sa, b, sb = e
        for nid, side in ((a, sa), (b, sb)):
            if nid not in rects:
                errors.append("%s edge %r names unknown node %r" % (tag, e, nid))
            if side not in SITE:
                errors.append("%s edge %r: side %r is not top/left/bottom/right" % (tag, e, side))
        if a in outgoing:
            outgoing[a] += 1
        if b in incoming:
            incoming[b] += 1
        if a in rects and b in rects and sa in SITE and sb in SITE:
            by_id = {n["id"]: n for n in nodes}
            route = predict_route(by_id[a], sa, by_id[b], sb)
            if route is None:
                errors.append("%s edge %r: side pair %s->%s is not one layout-grid uses, so its route can't be "
                              "checked - use bottom->top, left/right->top, bottom->left/right, left<->right "
                              "or right->right" % (tag, e, sa, sb))
                continue
            if sa == sb == "left":
                warnings.append("%s edge %r loops on the LEFT - layout-grid has no label position for that; "
                                "prefer a right-side loop (pattern C)" % (tag, e))
            for i in range(len(route) - 1):
                for k, rect in rects.items():
                    if k not in (a, b) and segment_hits(route[i], route[i + 1], rect):
                        errors.append("%s arrow %s->%s would run through node %s - reroute it "
                                      "(own End beside a decision, or a right-side loop)" % (tag, a, b, k))
    for n in nodes:
        if n["kind"] == "decision" and outgoing[n["id"]] < 2:
            errors.append("%s decision %s has %d way(s) out - a decision needs at least 2" % (tag, n["id"], outgoing[n["id"]]))
        if n["kind"] != "term" and n["kind"] != "parallel" and outgoing[n["id"]] == 0:
            warnings.append("%s node %s has no way out - dead end? (fine for a final step, else add an edge)" % (tag, n["id"]))
        if incoming[n["id"]] == 0 and outgoing[n["id"]] == 0:
            errors.append("%s node %s is not connected to anything" % (tag, n["id"]))
    for lab in chart.get("labels", []):
        r = (lab["left"], lab["top"], lab.get("w", 30), lab.get("h", 14))
        for k, rect in rects.items():
            if boxes_overlap(r, rect):
                errors.append("%s label %r sits on top of node %s" % (tag, lab["text"], k))
    return errors, warnings


# ----------------------------------------------------------------------------- Excel drawing
def rgb(h):
    return int(h[0:2], 16) + (int(h[2:4], 16) << 8) + (int(h[4:6], 16) << 16)


def chars(w32, pythoncom, tr, start, length):
    # TextRange2.Characters is a parameterised property; late-bound pywin32 cannot call it as
    # tr.Characters(a, b) ("Does not support a collection"), so invoke the property-get directly.
    dispid = tr._oleobj_.GetIDsOfNames("Characters")
    return w32.Dispatch(tr._oleobj_.Invoke(dispid, 0, pythoncom.DISPATCH_PROPERTYGET, True, start, length))


def style_text(com, shp, runs, color, margin):
    tf = shp.TextFrame2
    tf.WordWrap = -1
    tf.AutoSize = 0
    tf.VerticalAnchor = 3
    tf.MarginLeft = tf.MarginRight = margin
    tf.MarginTop = tf.MarginBottom = 2
    tr = tf.TextRange
    tr.Text = "".join(r[0] for r in runs)
    tr.Font.Name = "Arial"
    # Arial has no Bengali/Devanagari glyphs; without a complex-script font those runs render BLANK
    # in shapes (cells fall back, shapes don't) while every check still passes. Nirmala UI ships
    # with Windows 10/11 and covers the Indic scripts.
    tr.Font.NameComplexScript = "Nirmala UI"
    tr.Font.Fill.ForeColor.RGB = rgb(color)
    tr.ParagraphFormat.Alignment = 2
    pos = 1
    for s, bold, size in runs:
        if s:
            ch = chars(com["w32"], com["pythoncom"], tr, pos, len(s))
            ch.Font.Bold = -1 if bold else 0
            ch.Font.Size = size
        pos += len(s)


def add_node(com, ws, kind, runs, left, top, w, h, name):
    st = STYLE[kind]
    shp = ws.Shapes.AddShape(st["shape"], left, top, w, h)
    shp.Name = name
    shp.Placement = 3
    shp.Shadow.Visible = 0
    shp.Fill.Solid()
    shp.Fill.ForeColor.RGB = rgb(st["fill"])
    shp.Line.ForeColor.RGB = rgb(st["line"])
    shp.Line.Weight = 1.25
    if st["dash"]:
        shp.Line.DashStyle = 4
    style_text(com, shp, runs, st["text"], 0 if kind == "decision" else 6)
    return shp


def add_label(com, ws, text, left, top, w=30, h=14, size=9):
    tb = ws.Shapes.AddTextbox(1, left, top, w, h)
    tb.Placement = 3
    tb.Fill.Visible = 0
    tb.Line.Visible = 0
    style_text(com, tb, [(text, True, size)], LINE, 0)
    return tb


def draw(com, wb, xl, idx, chart):
    ws = wb.Worksheets(idx)
    ws.Name = chart["sheet"]
    ws.Rows(1).RowHeight = 24
    c = ws.Cells(1, 1)
    c.Value = chart.get("title", chart["sheet"])
    c.Font.Size = 16
    c.Font.Bold = True
    c.Font.Color = rgb("1F3864")
    c = ws.Cells(2, 1)
    c.Value = chart.get("subtitle", "")
    c.Font.Size = 9
    c.Font.Italic = True
    c.Font.Color = rgb("7F7F7F")

    kinds = []
    for n in chart["nodes"]:
        if n["kind"] not in kinds:
            kinds.append(n["kind"])
    add_label(com, ws, "Key:", 20, 46, w=28, size=8)
    x = 52
    for k in kinds:
        add_node(com, ws, k, [(STYLE[k]["label"], False, 8)], x, 44, 84, 18, "key_" + k)
        x += 92

    shapes = {}
    for n in chart["nodes"]:
        shapes[n["id"]] = add_node(com, ws, n["kind"], runs_of(n), n["cx"] - n["w"] / 2.0, n["y"], n["w"], n["h"], n["id"])

    unattached = []
    for a, sa, b, sb in chart["edges"]:
        same_x = abs((shapes[a].Left + shapes[a].Width / 2) - (shapes[b].Left + shapes[b].Width / 2)) < 0.5
        con = ws.Shapes.AddConnector(1 if (sa, sb) == ("bottom", "top") and same_x else 2, 0, 0, 10, 10)
        con.Name = "arrow_%s_%s" % (a, b)
        con.Placement = 3
        con.ConnectorFormat.BeginConnect(shapes[a], SITE[sa])
        con.ConnectorFormat.EndConnect(shapes[b], SITE[sb])
        con.Line.ForeColor.RGB = rgb(LINE)
        con.Line.Weight = 1.25
        con.Line.EndArrowheadStyle = 2
        cf = con.ConnectorFormat
        if not (cf.BeginConnected and cf.EndConnected and
                cf.BeginConnectedShape.Name == a and cf.EndConnectedShape.Name == b):
            unattached.append(con.Name)

    for lab in chart.get("labels", []):
        add_label(com, ws, lab["text"], lab["left"], lab["top"], lab.get("w", 30), lab.get("h", 14))

    last_row = max(s.BottomRightCell.Row for s in ws.Shapes) + 1
    last_col = max(s.BottomRightCell.Column for s in ws.Shapes) + 1
    ws.Activate()
    wb.Windows(1).DisplayGridlines = False
    xl.PrintCommunication = False
    ps = ws.PageSetup
    try:
        ps.PaperSize = 9
    except Exception as e:
        print("  note: A4 paper size not set:", e, flush=True)
    ps.Orientation = 1
    ps.Zoom = False
    ps.FitToPagesWide = 1
    ps.FitToPagesTall = 1
    ps.CenterHorizontally = True
    ps.LeftMargin = ps.RightMargin = xl.InchesToPoints(0.4)
    ps.TopMargin = ps.BottomMargin = xl.InchesToPoints(0.5)
    ps.PrintArea = ws.Range(ws.Cells(1, 1), ws.Cells(last_row, last_col)).Address
    xl.PrintCommunication = True
    ws.Range("A1").Select()
    print("drew %-32s %2d nodes  %2d arrows  %d unattached %s" % (
        chart["sheet"], len(chart["nodes"]), len(chart["edges"]), len(unattached), unattached), flush=True)
    return len(unattached)


class PrinterUnavailable(Exception):
    pass


def build(charts, out, pdf):
    import pythoncom
    import win32com.client as w32
    com = {"w32": w32, "pythoncom": pythoncom}
    pythoncom.CoInitialize()
    xl = w32.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    xl.ScreenUpdating = False
    try:
        wb = xl.Workbooks.Add()
        try:
            # Excel lays out pages through the Windows DEFAULT printer. If that printer is out of
            # reach (an office network printer, used from home) page setup fails at once and the
            # PDF export HANGS with no timeout. Probe first, fail fast, draw nothing.
            # Do NOT "fix" this by setting xl.ActivePrinter: that silently changes the user's
            # Windows default printer.
            try:
                wb.Worksheets(1).PageSetup.Orientation = 1
            except Exception:
                raise PrinterUnavailable(xl.ActivePrinter)
            wb.Styles("Normal").Font.Name = "Arial"
            while wb.Worksheets.Count < len(charts):
                wb.Worksheets.Add(None, wb.Worksheets(wb.Worksheets.Count))
            while wb.Worksheets.Count > len(charts):
                wb.Worksheets(wb.Worksheets.Count).Delete()
            bad = sum(draw(com, wb, xl, i + 1, c) for i, c in enumerate(charts))
            wb.Worksheets(1).Activate()
            wb.Worksheets(1).Range("A1").Select()
            wb.SaveAs(out, 51)
            wb.ExportAsFixedFormat(0, pdf)
            return bad
        finally:
            wb.Close(False)
            del wb
    finally:
        try:
            xl.Quit()
        except Exception:
            pass
        del xl


# ----------------------------------------------------------------------------- main
def main(argv):
    check_only = "--check-only" in argv
    args = [a for a in argv if a != "--check-only"]
    if len(args) < 3:
        sys.exit(__doc__)
    out, preview_dir, spec_paths = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:]
    charts = load_specs(spec_paths)

    all_errors = []
    names = [c.get("sheet", "") for c in charts]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        all_errors.append("duplicate sheet names: %s" % dupes)
    for c in charts:
        errs, warns = validate(c)
        all_errors += errs
        for w in warns:
            print("WARNING", w)
    if all_errors:
        for e in all_errors:
            print("ERROR", e)
        print("RESULT: FAIL - %d spec error(s); nothing was drawn" % len(all_errors))
        return 2
    print("spec check: %d chart(s) OK" % len(charts))
    if check_only:
        return 0

    if os.path.exists(out):
        print("RESULT: FAIL - refusing to overwrite %s. Pick a new name, or ask the user before replacing it." % out)
        return 3
    if not os.path.isdir(os.path.dirname(out)):
        print("RESULT: FAIL - the folder for %s does not exist; nothing was drawn" % out)
        return 2
    os.makedirs(preview_dir, exist_ok=True)
    pdf = os.path.join(preview_dir, "preview.pdf")
    if os.path.exists(pdf):
        os.remove(pdf)
    try:
        unattached = build(charts, out, pdf)
    except PrinterUnavailable as e:
        print("ERROR Excel cannot use the Windows default printer (%s) - it is probably out of reach "
              "(an office printer, away from the office)." % e)
        print("      Without it Excel can neither set the page nor export the preview (the export hangs).")
        print("      Fix (the user's choice, not Claude's): Settings > Bluetooth & devices > Printers & scanners "
              "> Microsoft Print to PDF > Set as default; or run this at the office.")
        print("RESULT: FAIL - no printer; nothing was saved")
        return 4

    # Proof from the saved file, not from Excel's memory: count shapes and connector links per tab.
    problems = unattached
    with zipfile.ZipFile(out) as z:
        drawings = sorted((n for n in z.namelist() if re.match(r"xl/drawings/drawing\d+\.xml$", n)),
                          key=lambda n: int(re.search(r"(\d+)\.xml$", n).group(1)))
        for name, chart in zip(drawings, charts):
            x = z.read(name).decode("utf-8")
            cons = len(re.findall(r"<xdr:cxnSp[ >]", x))
            links = min(x.count("<a:stCxn"), x.count("<a:endCxn"))
            want = len(chart["edges"])
            ok = cons == want and links == want
            problems += 0 if ok else 1
            print("file %-32s shapes %2d  arrows %2d/%2d  attached both ends %2d  %s" % (
                chart["sheet"], len(re.findall(r"<xdr:sp[ >]", x)), cons, want, links, "OK" if ok else "MISMATCH"))
        if len(drawings) != len(charts):
            problems += 1
            print("MISMATCH: %d drawing parts for %d charts" % (len(drawings), len(charts)))

    import fitz
    doc = fitz.open(pdf)
    for i, page in enumerate(doc):
        safe = re.sub(r"[^A-Za-z0-9]+", "-", charts[i]["sheet"] if i < len(charts) else "page").strip("-")
        png = os.path.join(preview_dir, "%02d-%s.png" % (i + 1, safe))
        page.get_pixmap(dpi=110).save(png)
        print("preview", png)
    if doc.page_count != len(charts):
        problems += 1
        print("MISMATCH: PDF has %d pages for %d charts (a chart spilled onto 2 pages?)" % (doc.page_count, len(charts)))
    doc.close()

    if problems:
        print("RESULT: FAIL - %d problem(s) above" % problems)
        return 1
    print("RESULT: PASS - saved %s. Now LOOK at every preview PNG before sending." % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
