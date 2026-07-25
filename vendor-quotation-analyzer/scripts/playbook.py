#!/usr/bin/env python3
"""
Self-improvement engine for vendor-quotation-analyzer.

Two data files live next to the skill (in reference/):
  - playbook.json    : accumulated, reusable patterns (hidden costs, red flags, winning asks, vendor notes)
  - decisions.jsonl  : one line per analysis run (winner, TCO, the 5 asks) -> the audit trail + raw material for learning

Commands:
  show                       Print the current playbook as compact hints to inject before an analysis.
  record <decision.json>     Append a decision record (a JSON file or '-' for stdin) to decisions.jsonl,
                             and fold its patterns into the playbook (increment seen counts).
  outcome <gstin|name> <text>
                             Attach a real-world outcome to the most recent decision involving that vendor
                             (e.g. "delivered on time", "ghosted after advance", "conceded 2-yr warranty"),
                             and update that vendor's note + winning-ask tallies in the playbook.

All writes are atomic-ish (write temp, replace). Offline, stdlib only.
"""
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, "..", "reference"))
PLAYBOOK = os.path.join(REF, "playbook.json")
DECISIONS = os.path.join(REF, "decisions.jsonl")

EMPTY_PLAYBOOK = {
    "version": 1,
    "updated": str(date.today()),
    "hidden_cost_patterns": [],   # {pattern, seen_count, note}
    "red_flag_patterns": [],      # {pattern, seen_count, note}
    "winning_asks": [],           # {ask, category, conceded_count, refused_count}
    "vendor_notes": {},           # gstin_or_name -> {assessment, outcome, last_seen}
}


def _load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read().strip()
    return json.loads(txt) if txt else default


def _save_json(path, obj):
    obj["updated"] = str(date.today())
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _bump(items, key_field, key_value, count_field, extra=None):
    for it in items:
        if it.get(key_field, "").strip().lower() == key_value.strip().lower():
            it[count_field] = it.get(count_field, 0) + 1
            return
    new = {key_field: key_value, count_field: 1}
    if extra:
        new.update(extra)
    items.append(new)


def show():
    pb = _load(PLAYBOOK, EMPTY_PLAYBOOK)
    hc = sorted(pb["hidden_cost_patterns"], key=lambda x: -x.get("seen_count", 0))[:12]
    rf = sorted(pb["red_flag_patterns"], key=lambda x: -x.get("seen_count", 0))[:12]
    wa = sorted(pb["winning_asks"], key=lambda x: -x.get("conceded_count", 0))[:8]
    print("# Learned so far (inject these as extra patterns before running):\n")
    print("## Hidden-cost patterns seen in real quotes:")
    print("\n".join(f"- {p['pattern']} (seen {p.get('seen_count',0)}x)" for p in hc) or "- (none yet)")
    print("\n## Vendor red-flag patterns confirmed:")
    print("\n".join(f"- {p['pattern']} (seen {p.get('seen_count',0)}x)" for p in rf) or "- (none yet)")
    print("\n## Asks vendors have actually conceded (lead with these):")
    print("\n".join(f"- [{a.get('category','?')}] {a['ask']} (conceded {a.get('conceded_count',0)}x, refused {a.get('refused_count',0)}x)" for a in wa) or "- (none yet)")
    notes = pb.get("vendor_notes", {})
    if notes:
        print("\n## Vendors we have history with:")
        for k, v in list(notes.items())[:15]:
            print(f"- {k}: {v.get('outcome') or v.get('assessment','')} (last {v.get('last_seen','?')})")


def record(src):
    raw = sys.stdin.read() if src == "-" else open(src, "r", encoding="utf-8").read()
    dec = json.loads(raw)
    dec.setdefault("date", str(date.today()))
    # append raw decision to the jsonl audit trail
    with open(DECISIONS, "a", encoding="utf-8") as f:
        f.write(json.dumps(dec, ensure_ascii=False) + "\n")
    # fold patterns into the playbook
    pb = _load(PLAYBOOK, EMPTY_PLAYBOOK)
    for p in dec.get("hidden_costs_found", []):
        _bump(pb["hidden_cost_patterns"], "pattern", p, "seen_count")
    for p in dec.get("red_flags_found", []):
        _bump(pb["red_flag_patterns"], "pattern", p, "seen_count")
    # Register each ask at neutral (0/0). Counts only move when a real outcome is logged.
    for a in dec.get("asks", []):
        ask_text = a.get("ask") if isinstance(a, dict) else str(a)
        cat = a.get("category", "?") if isinstance(a, dict) else "?"
        if not any(x.get("ask", "").strip().lower() == ask_text.strip().lower() for x in pb["winning_asks"]):
            pb["winning_asks"].append({"ask": ask_text, "category": cat, "conceded_count": 0, "refused_count": 0})
    # vendor notes for every vendor seen
    for v in dec.get("vendors", []):
        key = v.get("gstin") or v.get("name")
        if not key:
            continue
        note = pb["vendor_notes"].get(key, {})
        note["assessment"] = v.get("assessment", note.get("assessment", ""))
        note["last_seen"] = dec["date"]
        if v.get("name") and "name" not in note:
            note["name"] = v["name"]
        pb["vendor_notes"][key] = note
    _save_json(PLAYBOOK, pb)
    print(f"Recorded decision ({dec.get('winner','?')}) to decisions.jsonl and updated playbook.json")


def outcome(vendor_key, text):
    pb = _load(PLAYBOOK, EMPTY_PLAYBOOK)
    note = pb["vendor_notes"].get(vendor_key, {})
    note["outcome"] = text
    note["last_seen"] = str(date.today())
    pb["vendor_notes"][vendor_key] = note
    # crude signal: if an outcome mentions a conceded/refused ask, nudge tallies
    low = text.lower()
    for a in pb["winning_asks"]:
        akey = a["ask"].lower().split()[0:3]
        if akey and all(w in low for w in akey[:2]):
            if any(w in low for w in ("conceded", "agreed", "gave", "granted", "accepted")):
                a["conceded_count"] = a.get("conceded_count", 0) + 1
            elif any(w in low for w in ("refused", "declined", "rejected", "no ")):
                a["refused_count"] = a.get("refused_count", 0) + 1
    _save_json(PLAYBOOK, pb)
    print(f"Outcome recorded for {vendor_key}: {text}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    cmd = a[0]
    if cmd == "show":
        show()
    elif cmd == "record" and len(a) >= 2:
        record(a[1])
    elif cmd == "outcome" and len(a) >= 3:
        outcome(a[1], " ".join(a[2:]))
    else:
        print("Bad args. See --help.", file=sys.stderr)
        sys.exit(2)
