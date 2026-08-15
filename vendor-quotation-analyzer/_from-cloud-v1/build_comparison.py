#!/usr/bin/env python3
"""
build_comparison.py — Vendor quotation comparison engine.

Takes a normalized JSON description of vendor quotes and computes, for each
vendor: landed cost, ITC/VAT-adjusted effective cost, a payment-term financing
cost, total cost of ownership (TCO), a weighted decision score, and the
"cherry-pick basket" (cheapest source per line). Writes a formatted Excel
workbook (also a CSV of the headline comparison) and prints a markdown summary
so the analysis can be dropped straight into the reply.

USAGE
    python scripts/build_comparison.py data.json --out /mnt/user-data/outputs/vendor_comparison.xlsx

INPUT JSON SCHEMA
{
  "project": {
    "title": "Submersible pump procurement",     # optional
    "currency_symbol": "INR ",                    # optional, prefixes money in output (e.g. "₹")
    "cost_of_capital_annual_pct": 12,             # optional, default 12 — used to price payment terms
    "tco_years": 3,                               # optional, default 3 — horizon for ongoing costs
    "buyer_can_claim_itc": true,                  # optional, default true — can buyer recover input GST/VAT?
    "weights": {                                  # optional; defaults below. Normalized automatically.
        "cost": 0.50, "lead_time": 0.15, "warranty": 0.10, "vetting": 0.25
    }
  },
  "vendors": [
    {
      "name": "Vendor A",                         # required
      "line_items": [                             # required: the priced lines
         {"item": "5 HP pump", "qty": 2, "unit_price": 42000},
         {"item": "Control panel", "qty": 2, "unit_price": 8000}
      ],
      "discount_pct": 5,            # optional, % off the goods subtotal
      "discount_amount": 0,        # optional, flat amount off after discount_pct
      "freight": 3000,             # optional, delivery/transport (entered as final amount)
      "other_charges": 1500,       # optional, P&F + loading + insurance + install etc (final amount)
      "gst_rate_pct": 18,          # optional, default 0 — tax rate on the goods value
      "price_includes_gst": false, # optional, default false — are unit_prices tax-inclusive?
      "vendor_gst_registered": true,# optional, default true — if true and buyer_can_claim_itc, tax is recoverable
      "advance_pct": 50,           # optional, default 0 — % of invoice paid upfront (day 0)
      "credit_days": 0,            # optional, default 0 — net credit days on the balance, after delivery
      "lead_time_days": 14,        # optional, default 0
      "warranty_months": 12,       # optional, default 0
      "amc_per_year": 2000,        # optional, default 0 — maintenance cost/yr, charged AFTER warranty
      "consumables_per_year": 0,   # optional, default 0 — consumable cost/yr, charged from day 1
      "vetting_score": 80          # optional, 0-100 from the vendor-vetting step (higher = safer). If
                                   #   omitted it is treated as 50 (neutral) and that is flagged.
    }
  ]
}

KEY MODELLING ASSUMPTIONS (documented so the numbers are defensible)
- Tax: goods value is put on an exclusive basis; GST/VAT = goods x rate. If the vendor is registered and
  the buyer can claim input credit, that tax is recoverable, so "effective cost" excludes it; otherwise the
  tax is a real cost. Freight/other are taken as final amounts and left tax-neutral in the model.
- Financing cost prices the payment SCHEDULE against a neutral reference of "pay in full on delivery":
  the advance is carried from day 0 to delivery (a cost); the balance is deferred by the credit period
  (a benefit). financing = advance_amt * r_daily * lead_days  -  balance_amt * r_daily * credit_days.
  So generous credit lowers cash cost and a big advance raises it. r_daily = annual_rate / 365.
- TCO = financing-adjusted cash cost + consumables(all years) + AMC(years beyond the warranty period).
- Cherry-pick basket is goods-only (pre-tax, pre-freight): an indicative FLOOR and a negotiation lever,
  not necessarily an executable split (ignores MOQ, mixing freight, etc.). Flagged as such in output.
"""

import argparse
import csv
import json
import sys
from pathlib import Path


def num(v, default=0.0):
    try:
        if v is None:
            return float(default)
        return float(v)
    except (TypeError, ValueError):
        return float(default)


def compute_vendor(v, coc_annual_pct, tco_years, buyer_can_claim_itc):
    name = v.get("name", "Vendor")
    items = v.get("line_items", []) or []
    goods = sum(num(li.get("qty"), 0) * num(li.get("unit_price"), 0) for li in items)

    disc_pct = num(v.get("discount_pct"), 0)
    disc_amt = num(v.get("discount_amount"), 0)
    goods_after_disc = goods * (1 - disc_pct / 100.0) - disc_amt
    if goods_after_disc < 0:
        goods_after_disc = 0.0

    rate = num(v.get("gst_rate_pct"), 0) / 100.0
    inclusive = bool(v.get("price_includes_gst", False))
    if inclusive and rate > 0:
        taxable_goods = goods_after_disc / (1 + rate)
        gst = goods_after_disc - taxable_goods
    else:
        taxable_goods = goods_after_disc
        gst = taxable_goods * rate

    freight = num(v.get("freight"), 0)
    other = num(v.get("other_charges"), 0)

    invoice_total = taxable_goods + gst + freight + other

    registered = bool(v.get("vendor_gst_registered", True))
    itc_recoverable = gst if (registered and buyer_can_claim_itc) else 0.0
    effective_cost = invoice_total - itc_recoverable  # what the buyer truly bears

    # Payment-term financing cost (priced against pay-in-full-on-delivery)
    r_daily = (coc_annual_pct / 100.0) / 365.0
    advance_pct = num(v.get("advance_pct"), 0)
    credit_days = num(v.get("credit_days"), 0)
    lead_days = num(v.get("lead_time_days"), 0)
    advance_amt = invoice_total * advance_pct / 100.0
    balance_amt = invoice_total - advance_amt
    advance_carry = advance_amt * r_daily * lead_days        # cost of paying early
    credit_benefit = balance_amt * r_daily * credit_days     # benefit of paying late
    financing_cost = advance_carry - credit_benefit

    cash_cost = effective_cost + financing_cost

    # TCO
    warranty_years = num(v.get("warranty_months"), 0) / 12.0
    amc = num(v.get("amc_per_year"), 0)
    cons = num(v.get("consumables_per_year"), 0)
    amc_years = max(0.0, tco_years - warranty_years)
    ongoing = cons * tco_years + amc * amc_years
    tco = cash_cost + ongoing

    vetting_raw = v.get("vetting_score", None)
    vetting = num(vetting_raw, 50)
    vetting_missing = vetting_raw is None

    return {
        "name": name,
        "goods": goods,
        "goods_after_disc": goods_after_disc,
        "taxable_goods": taxable_goods,
        "gst": gst,
        "freight": freight,
        "other": other,
        "invoice_total": invoice_total,
        "itc_recoverable": itc_recoverable,
        "effective_cost": effective_cost,
        "financing_cost": financing_cost,
        "cash_cost": cash_cost,
        "ongoing": ongoing,
        "tco": tco,
        "lead_time_days": lead_days,
        "warranty_months": num(v.get("warranty_months"), 0),
        "advance_pct": advance_pct,
        "credit_days": credit_days,
        "vetting": vetting,
        "vetting_missing": vetting_missing,
        "items": items,
    }


def score_vendors(rows, weights):
    if not rows:
        return
    min_tco = min(r["tco"] for r in rows)
    leads = [r["lead_time_days"] for r in rows]
    pos_leads = [x for x in leads if x > 0]
    min_lead = min(pos_leads) if pos_leads else 0
    max_war = max((r["warranty_months"] for r in rows), default=0)
    max_vet = max((r["vetting"] for r in rows), default=0)

    wsum = sum(weights.values()) or 1.0
    for r in rows:
        s_cost = (min_tco / r["tco"] * 100) if r["tco"] > 0 else 100.0
        if min_lead > 0 and r["lead_time_days"] > 0:
            s_lead = min_lead / r["lead_time_days"] * 100
        else:
            s_lead = 100.0
        s_war = (r["warranty_months"] / max_war * 100) if max_war > 0 else 100.0
        s_vet = (r["vetting"] / max_vet * 100) if max_vet > 0 else 100.0
        r["s_cost"], r["s_lead"], r["s_war"], r["s_vet"] = s_cost, s_lead, s_war, s_vet
        r["score"] = (
            weights["cost"] * s_cost
            + weights["lead_time"] * s_lead
            + weights["warranty"] * s_war
            + weights["vetting"] * s_vet
        ) / wsum


def cherry_pick(rows):
    """Cheapest unit price per item across vendors. Returns (basket_total, per_item)."""
    catalog = {}  # key -> {"item": display, "qty": qty, "best_price": p, "best_vendor": name}
    for r in rows:
        for li in r["items"]:
            disp = str(li.get("item", "")).strip()
            key = disp.lower()
            if not key:
                continue
            price = num(li.get("unit_price"), 0)
            qty = num(li.get("qty"), 0)
            if key not in catalog:
                catalog[key] = {"item": disp, "qty": qty, "best_price": price, "best_vendor": r["name"]}
            else:
                c = catalog[key]
                if c["qty"] == 0 and qty:
                    c["qty"] = qty
                if price < c["best_price"]:
                    c["best_price"], c["best_vendor"] = price, r["name"]
    basket = sum(c["best_price"] * c["qty"] for c in catalog.values())
    return basket, list(catalog.values())


def money(x, sym):
    return f"{sym}{x:,.0f}"


def print_summary(rows, basket, picks, sym, weights, project):
    title = project.get("title", "Vendor comparison")
    print(f"\n## {title}\n")
    winner = max(rows, key=lambda r: r["score"]) if rows else None
    if winner:
        print(f"Recommended on the weighted score: **{winner['name']}** "
              f"({winner['score']:.1f}/100). Weights — cost {weights['cost']:.0%}, "
              f"lead time {weights['lead_time']:.0%}, warranty {weights['warranty']:.0%}, "
              f"vetting {weights['vetting']:.0%}.\n")

    # headline comparison table
    hdr = ["Metric"] + [r["name"] for r in rows]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "---|" * len(hdr))

    def row(label, fn):
        print("| " + label + " | " + " | ".join(fn(r) for r in rows) + " |")

    row("Goods (after discount)", lambda r: money(r["goods_after_disc"], sym))
    row("GST/VAT", lambda r: money(r["gst"], sym))
    row("Freight + other", lambda r: money(r["freight"] + r["other"], sym))
    row("Invoice total", lambda r: money(r["invoice_total"], sym))
    row("Effective cost (after ITC)", lambda r: money(r["effective_cost"], sym))
    row("Financing cost (terms)", lambda r: money(r["financing_cost"], sym))
    row("Cash cost (terms-adj.)", lambda r: money(r["cash_cost"], sym))
    row("TCO", lambda r: money(r["tco"], sym))
    row("Lead time (days)", lambda r: f"{r['lead_time_days']:.0f}")
    row("Warranty (months)", lambda r: f"{r['warranty_months']:.0f}")
    row("Advance / credit", lambda r: f"{r['advance_pct']:.0f}% / {r['credit_days']:.0f}d")
    row("Vetting score", lambda r: f"{r['vetting']:.0f}" + ("*" if r["vetting_missing"] else ""))
    row("WEIGHTED SCORE", lambda r: f"{r['score']:.1f}")

    if any(r["vetting_missing"] for r in rows):
        print("\n*Vetting score not supplied for one or more vendors — treated as 50 (neutral). "
              "Complete Phase 3 vetting and re-run for a reliable score.")

    print(f"\n**Cherry-pick basket (goods-only floor):** {money(basket, sym)} — "
          "indicative best case if the order is split to the cheapest source per line "
          "(ignores tax, freight, and MOQ; use as a benchmark and negotiation lever).")
    for p in picks:
        print(f"  - {p['item']}: cheapest is {p['best_vendor']} at {money(p['best_price'], sym)}/unit")


def write_xlsx(path, rows, basket, picks, sym, weights, project):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("\n[warn] openpyxl not installed — skipping .xlsx (CSV still written). "
              "Install with: pip install openpyxl --break-system-packages", file=sys.stderr)
        return False

    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="1F4E5F")
    head_font = Font(bold=True, color="FFFFFF")
    best_fill = PatternFill("solid", fgColor="E3F2E1")
    win_fill = PatternFill("solid", fgColor="FFF3C4")
    bold = Font(bold=True)
    thin = Side(style="thin", color="D0D0D0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    money_fmt = f'"{sym}"#,##0'

    def style_header(ws, ncols):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill = head_fill
            cell.font = head_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border

    winner = max(rows, key=lambda r: r["score"]) if rows else None

    # --- Comparison sheet ---
    ws = wb.active
    ws.title = "Comparison"
    ws.cell(row=1, column=1, value="Metric")
    for j, r in enumerate(rows, start=2):
        ws.cell(row=1, column=j, value=r["name"])
    style_header(ws, len(rows) + 1)

    metrics = [
        ("Goods (after discount)", lambda r: r["goods_after_disc"], True),
        ("GST / VAT", lambda r: r["gst"], True),
        ("Freight + other", lambda r: r["freight"] + r["other"], True),
        ("Invoice total", lambda r: r["invoice_total"], True),
        ("Effective cost (after ITC)", lambda r: r["effective_cost"], True),
        ("Financing cost (payment terms)", lambda r: r["financing_cost"], True),
        ("Cash cost (terms-adjusted)", lambda r: r["cash_cost"], True),
        ("Total cost of ownership", lambda r: r["tco"], True),
        ("Lead time (days)", lambda r: r["lead_time_days"], False),
        ("Warranty (months)", lambda r: r["warranty_months"], False),
        ("Advance %", lambda r: r["advance_pct"], False),
        ("Credit (days)", lambda r: r["credit_days"], False),
        ("Vetting score (0-100)", lambda r: r["vetting"], False),
    ]
    cost_like = {"Cash cost (terms-adjusted)", "Total cost of ownership", "Effective cost (after ITC)"}
    rr = 2
    for label, fn, is_money in metrics:
        ws.cell(row=rr, column=1, value=label).font = bold
        vals = [fn(r) for r in rows]
        best = min(vals) if label in cost_like else None
        for j, (r, val) in enumerate(zip(rows, vals), start=2):
            cell = ws.cell(row=rr, column=j, value=round(val, 2))
            cell.border = border
            if is_money:
                cell.number_format = money_fmt
            if best is not None and abs(val - best) < 1e-6:
                cell.fill = best_fill
        ws.cell(row=rr, column=1).border = border
        rr += 1
    # weighted score row
    ws.cell(row=rr, column=1, value="WEIGHTED SCORE").font = bold
    for j, r in enumerate(rows, start=2):
        cell = ws.cell(row=rr, column=j, value=round(r["score"], 1))
        cell.font = bold
        cell.border = border
        if winner and r["name"] == winner["name"]:
            cell.fill = win_fill
    ws.column_dimensions["A"].width = 30
    for j in range(2, len(rows) + 2):
        ws.column_dimensions[ws.cell(row=1, column=j).coordinate[0]].width = 16

    # --- Scorecard sheet ---
    ws2 = wb.create_sheet("Scorecard")
    headers = ["Vendor", f"Cost ({weights['cost']:.0%})", f"Lead time ({weights['lead_time']:.0%})",
               f"Warranty ({weights['warranty']:.0%})", f"Vetting ({weights['vetting']:.0%})", "Weighted score"]
    for c, h in enumerate(headers, start=1):
        ws2.cell(row=1, column=c, value=h)
    style_header(ws2, len(headers))
    for i, r in enumerate(rows, start=2):
        ws2.cell(row=i, column=1, value=r["name"])
        for c, key in enumerate(["s_cost", "s_lead", "s_war", "s_vet"], start=2):
            cell = ws2.cell(row=i, column=c, value=round(r[key], 1))
            cell.border = border
        sc = ws2.cell(row=i, column=6, value=round(r["score"], 1))
        sc.font = bold
        sc.border = border
        ws2.cell(row=i, column=1).border = border
        if winner and r["name"] == winner["name"]:
            sc.fill = win_fill
    ws2.column_dimensions["A"].width = 22
    for col in "BCDEF":
        ws2.column_dimensions[col].width = 16

    # --- Line Items sheet ---
    ws3 = wb.create_sheet("Line Items")
    # union of items preserving order of first appearance
    order, seen = [], set()
    for r in rows:
        for li in r["items"]:
            disp = str(li.get("item", "")).strip()
            k = disp.lower()
            if disp and k not in seen:
                seen.add(k)
                order.append(disp)
    li_headers = ["Item", "Qty"] + [r["name"] for r in rows] + ["Cheapest"]
    for c, h in enumerate(li_headers, start=1):
        ws3.cell(row=1, column=c, value=h)
    style_header(ws3, len(li_headers))
    for i, item in enumerate(order, start=2):
        key = item.lower()
        ws3.cell(row=i, column=1, value=item)
        qty_val = 0
        prices = []
        for j, r in enumerate(rows, start=3):
            match = next((li for li in r["items"] if str(li.get("item", "")).strip().lower() == key), None)
            if match:
                qty_val = qty_val or num(match.get("qty"), 0)
                p = num(match.get("unit_price"), 0)
                prices.append((p, r["name"]))
                cell = ws3.cell(row=i, column=j, value=round(p, 2))
                cell.number_format = money_fmt
                cell.border = border
            else:
                ws3.cell(row=i, column=j, value="—").border = border
        ws3.cell(row=i, column=2, value=qty_val)
        if prices:
            best_p, best_v = min(prices, key=lambda t: t[0])
            ws3.cell(row=i, column=len(li_headers), value=f"{best_v} ({money(best_p, sym)})").border = border
            # highlight the cheapest cell
            for j, r in enumerate(rows, start=3):
                if r["name"] == best_v:
                    ws3.cell(row=i, column=j).fill = best_fill
    ws3.column_dimensions["A"].width = 32
    ws3.column_dimensions["B"].width = 8
    for j in range(3, len(rows) + 3):
        ws3.column_dimensions[ws3.cell(row=1, column=j).coordinate[0]].width = 15
    ws3.column_dimensions[ws3.cell(row=1, column=len(li_headers)).coordinate[0]].width = 22

    # --- Cherry-pick sheet ---
    ws4 = wb.create_sheet("Cherry-pick")
    for c, h in enumerate(["Item", "Qty", "Cheapest vendor", "Unit price", "Line total"], start=1):
        ws4.cell(row=1, column=c, value=h)
    style_header(ws4, 5)
    i = 2
    for p in picks:
        ws4.cell(row=i, column=1, value=p["item"]).border = border
        ws4.cell(row=i, column=2, value=p["qty"]).border = border
        ws4.cell(row=i, column=3, value=p["best_vendor"]).border = border
        c4 = ws4.cell(row=i, column=4, value=round(p["best_price"], 2)); c4.number_format = money_fmt; c4.border = border
        c5 = ws4.cell(row=i, column=5, value=round(p["best_price"] * p["qty"], 2)); c5.number_format = money_fmt; c5.border = border
        i += 1
    tot = ws4.cell(row=i, column=1, value="BASKET FLOOR (goods only)"); tot.font = bold
    bc = ws4.cell(row=i, column=5, value=round(basket, 2)); bc.font = bold; bc.number_format = money_fmt
    ws4.cell(row=i + 1, column=1,
             value="Indicative floor — ignores tax, freight, MOQ. Use as benchmark / negotiation lever.")
    ws4.column_dimensions["A"].width = 34
    for col in "BCDE":
        ws4.column_dimensions[col].width = 18

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return True


def write_csv(path, rows, sym):
    csv_path = str(Path(path).with_suffix(".csv"))
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Metric"] + [r["name"] for r in rows])
        defs = [
            ("Goods (after discount)", "goods_after_disc"),
            ("GST/VAT", "gst"),
            ("Invoice total", "invoice_total"),
            ("Effective cost (after ITC)", "effective_cost"),
            ("Financing cost", "financing_cost"),
            ("Cash cost (terms-adjusted)", "cash_cost"),
            ("TCO", "tco"),
            ("Lead time (days)", "lead_time_days"),
            ("Warranty (months)", "warranty_months"),
            ("Vetting score", "vetting"),
            ("Weighted score", "score"),
        ]
        for label, key in defs:
            w.writerow([label] + [round(r[key], 2) for r in rows])
    return csv_path


def main():
    ap = argparse.ArgumentParser(description="Vendor quotation comparison engine")
    ap.add_argument("data", help="Path to the normalized input JSON")
    ap.add_argument("--out", default="vendor_comparison.xlsx", help="Output .xlsx path")
    args = ap.parse_args()

    try:
        data = json.loads(Path(args.data).read_text())
    except Exception as e:
        print(f"Could not read JSON ({args.data}): {e}", file=sys.stderr)
        sys.exit(1)

    project = data.get("project", {}) or {}
    sym = project.get("currency_symbol", "INR ")
    coc = num(project.get("cost_of_capital_annual_pct"), 12)
    tco_years = num(project.get("tco_years"), 3)
    buyer_itc = bool(project.get("buyer_can_claim_itc", True))

    default_w = {"cost": 0.50, "lead_time": 0.15, "warranty": 0.10, "vetting": 0.25}
    w = dict(default_w)
    for k, v in (project.get("weights", {}) or {}).items():
        if k in w:
            w[k] = num(v, w[k])

    vendors = data.get("vendors", []) or []
    if not vendors:
        print("No vendors found in JSON.", file=sys.stderr)
        sys.exit(1)

    rows = [compute_vendor(v, coc, tco_years, buyer_itc) for v in vendors]
    score_vendors(rows, w)
    basket, picks = cherry_pick(rows)

    print_summary(rows, basket, picks, sym, w, project)

    ok = write_xlsx(args.out, rows, basket, picks, sym, w, project)
    csv_path = write_csv(args.out, rows, sym)
    if ok:
        print(f"\n[written] {args.out}")
    print(f"[written] {csv_path}")


if __name__ == "__main__":
    main()
