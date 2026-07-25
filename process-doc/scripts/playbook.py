#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Self-improvement engine for process-doc.

Two data files live in references/:
  - playbook.json   : accumulated, reusable knowledge (house vocabulary, phrasing
                      corrections, source recipes, documented-system registry)
  - decisions.jsonl : one line per doc produced -> audit trail + raw material

Commands:
  show                          Print the playbook as compact hints. Run this
                                BEFORE writing a doc.
  record <record.json|->        Append a run record and fold its lessons in.
  correct "<wrong>" "<right>" [--why "..."]
                                Tony corrected wording//a fact. Store it so the
                                next doc is right the first time.
  recipe <ext> "<how>"          Remember how to get usable content out of a
                                source type that needed a workaround.
  inference <topic> <confirmed|corrected> "<truth>"
                                Close the loop on something that was inferred
                                and then verified or fixed.

Offline, stdlib only. Atomic writes.
"""
import json, os, sys, argparse
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, "..", "references"))
PLAYBOOK = os.path.join(REF, "playbook.json")
DECISIONS = os.path.join(REF, "decisions.jsonl")

EMPTY = {
    "version": 1,
    "updated": str(date.today()),
    "note": "This file LEARNS. scripts/playbook.py folds lessons in after each doc. Read it before writing; don't hand-edit unless you know the shape.",
    "house_vocabulary": [],      # {term, meaning, seen_count}
    "phrasing_corrections": [],  # {wrong, right, why, seen_count}
    "source_recipes": [],        # {ext, how, seen_count}
    "documented_systems": [],    # {system, file, one_liner, contrast_with, date}
    "inference_log": [],         # {topic, status, truth, date}
}


def _load():
    if not os.path.exists(PLAYBOOK):
        return json.loads(json.dumps(EMPTY))
    with open(PLAYBOOK, encoding="utf-8") as f:
        txt = f.read().strip()
    return json.loads(txt) if txt else json.loads(json.dumps(EMPTY))


def _save(obj):
    obj["updated"] = str(date.today())
    os.makedirs(REF, exist_ok=True)
    tmp = PLAYBOOK + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, PLAYBOOK)


def _bump(items, key_field, key_value, extra=None):
    """Increment an existing entry (case-insensitive) or append a new one."""
    kv = (key_value or "").strip().lower()
    for it in items:
        if (it.get(key_field, "") or "").strip().lower() == kv:
            it["seen_count"] = it.get("seen_count", 0) + 1
            if extra:
                it.update({k: v for k, v in extra.items() if v})
            return it
    new = {key_field: key_value, "seen_count": 1}
    if extra:
        new.update(extra)
    items.append(new)
    return new


# ------------------------------------------------------------------ show ---
def cmd_show(_a):
    p = _load()
    if all(not p.get(k) for k in
           ("house_vocabulary", "phrasing_corrections", "source_recipes",
            "documented_systems", "inference_log")):
        print("Playbook is empty - nothing learned yet. Write the doc, then "
              "run `playbook.py record` so the next one starts smarter.")
        return

    print(f"PROCESS-DOC PLAYBOOK  (v{p.get('version')}, updated {p.get('updated')})")

    if p.get("phrasing_corrections"):
        print("\nPHRASING - already corrected once, don't repeat:")
        for c in sorted(p["phrasing_corrections"], key=lambda x: -x.get("seen_count", 0)):
            why = f"  ({c['why']})" if c.get("why") else ""
            print(f"  x '{c['wrong']}'  ->  '{c['right']}'{why}")

    if p.get("house_vocabulary"):
        print("\nHOUSE VOCABULARY - use these exact terms:")
        for v in sorted(p["house_vocabulary"], key=lambda x: -x.get("seen_count", 0)):
            print(f"  - {v['term']}: {v.get('meaning','')}")

    if p.get("documented_systems"):
        print("\nALREADY DOCUMENTED - keep contrasts consistent:")
        for s in p["documented_systems"]:
            c = f"  [vs {s['contrast_with']}]" if s.get("contrast_with") else ""
            print(f"  - {s['system']}: {s.get('one_liner','')}{c}")
            if s.get("file"):
                print(f"      {s['file']}")

    if p.get("source_recipes"):
        print("\nSOURCE RECIPES - what worked for these file types:")
        for r in sorted(p["source_recipes"], key=lambda x: -x.get("seen_count", 0)):
            print(f"  - {r['ext']}: {r['how']}")

    if p.get("inference_log"):
        open_items = [i for i in p["inference_log"] if i.get("status") == "unconfirmed"]
        settled = [i for i in p["inference_log"] if i.get("status") != "unconfirmed"]
        if settled:
            print("\nSETTLED FACTS - previously inferred, now known:")
            for i in settled:
                print(f"  - {i['topic']}: {i['truth']}  [{i['status']}]")
        if open_items:
            print("\nSTILL UNCONFIRMED - re-flag if reused:")
            for i in open_items:
                print(f"  ? {i['topic']}: {i['truth']}")


# ---------------------------------------------------------------- record ---
def cmd_record(a):
    raw = sys.stdin.read() if a.record == "-" else open(a.record, encoding="utf-8").read()
    try:
        rec = json.loads(raw)
    except json.JSONDecodeError as e:
        # Nearly always a Windows path: "D:\Download\x.docx" has invalid \D and \x
        # escapes. Recover rather than dumping a traceback on the user.
        try:
            rec = json.loads(raw.replace("\\", "\\\\"))
            print("(note: unescaped backslashes in the JSON were auto-fixed - "
                  "write Windows paths as D:\\\\Download\\\\file.docx, or use forward slashes)")
        except json.JSONDecodeError:
            print(f"Could not parse that JSON: {e}")
            print("Common cause: a Windows path like \"D:\\Download\\x.docx\" - "
                  "backslashes must be doubled, or just use \"D:/Download/x.docx\".")
            sys.exit(1)
    rec.setdefault("date", str(date.today()))

    os.makedirs(REF, exist_ok=True)
    with open(DECISIONS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    p = _load()
    if rec.get("system"):
        entry = {
            "system": rec["system"],
            "file": rec.get("file", ""),
            "one_liner": rec.get("one_liner", ""),
            "contrast_with": rec.get("contrast_with", ""),
            "date": rec["date"],
        }
        existing = [s for s in p["documented_systems"] if s["system"].lower() == rec["system"].lower()]
        if existing:
            existing[0].update({k: v for k, v in entry.items() if v})
        else:
            p["documented_systems"].append(entry)

    for term in rec.get("vocabulary", []):
        if isinstance(term, dict):
            _bump(p["house_vocabulary"], "term", term.get("term", ""),
                  {"meaning": term.get("meaning", "")})
        else:
            _bump(p["house_vocabulary"], "term", term)

    for r in rec.get("recipes", []):
        _bump(p["source_recipes"], "ext", r.get("ext", ""), {"how": r.get("how", "")})

    for inf in rec.get("inferences", []):
        p["inference_log"].append({
            "topic": inf.get("topic", ""),
            "status": inf.get("status", "unconfirmed"),
            "truth": inf.get("truth", ""),
            "date": rec["date"],
        })

    _save(p)
    print(f"Recorded '{rec.get('system','(unnamed)')}'. Playbook now knows "
          f"{len(p['documented_systems'])} system(s), "
          f"{len(p['phrasing_corrections'])} phrasing rule(s), "
          f"{len(p['house_vocabulary'])} term(s).")


# --------------------------------------------------------------- correct ---
def cmd_correct(a):
    p = _load()
    _bump(p["phrasing_corrections"], "wrong", a.wrong,
          {"right": a.right, "why": a.why or ""})
    _save(p)
    print(f"Learned: '{a.wrong}' -> '{a.right}'")


def cmd_recipe(a):
    p = _load()
    _bump(p["source_recipes"], "ext", a.ext, {"how": a.how})
    _save(p)
    print(f"Learned recipe for {a.ext}.")


def cmd_inference(a):
    p = _load()
    for i in p["inference_log"]:
        if i["topic"].strip().lower() == a.topic.strip().lower():
            i.update({"status": a.status, "truth": a.truth, "date": str(date.today())})
            _save(p)
            print(f"Updated inference '{a.topic}' -> {a.status}.")
            return
    p["inference_log"].append({"topic": a.topic, "status": a.status,
                               "truth": a.truth, "date": str(date.today())})
    _save(p)
    print(f"Logged inference '{a.topic}' as {a.status}.")


def main():
    ap = argparse.ArgumentParser(description="process-doc learning engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("show").set_defaults(func=cmd_show)

    r = sub.add_parser("record"); r.add_argument("record"); r.set_defaults(func=cmd_record)

    c = sub.add_parser("correct")
    c.add_argument("wrong"); c.add_argument("right"); c.add_argument("--why")
    c.set_defaults(func=cmd_correct)

    rc = sub.add_parser("recipe")
    rc.add_argument("ext"); rc.add_argument("how"); rc.set_defaults(func=cmd_recipe)

    i = sub.add_parser("inference")
    i.add_argument("topic")
    i.add_argument("status", choices=["confirmed", "corrected", "unconfirmed"])
    i.add_argument("truth")
    i.set_defaults(func=cmd_inference)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
