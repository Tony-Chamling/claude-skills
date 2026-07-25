#!/usr/bin/env python3
"""
Learning engine for the office-organiser skill.

One data file: reference/playbook.json (schema version 3, shared with app-forge).
Offline, stdlib only, atomic writes.

Commands
--------
  show [--scope drive|local|*] [--all]
        Print active lessons as compact hints to apply before planning a run.
        --all includes retired lessons.

  learn --category CAT --lesson TEXT --evidence TEXT
        [--scope S] [--source SRC] [--confidence F] [--id SLUG]
        Add a lesson, or strengthen an existing one that already covers it.
        Categories: rule strategy pitfall anti-pattern domain note
        Sources:    owner-correction run-experience seed

  confirm <id>
        Applied the lesson and reality agreed. Refreshes last_confirmed and
        nudges confidence up slightly (capped at 0.95).

  contradict <id> --evidence TEXT
        Applied the lesson and reality disagreed. Multiplies confidence by 0.6
        and appends the contradiction. Below 0.3 the lesson auto-retires.
        The real outcome always beats the stored memory.

  list  Terse id/confidence/category listing, for pruning.
"""
import argparse
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYBOOK = os.path.normpath(os.path.join(HERE, "..", "reference", "playbook.json"))

CATEGORIES = ("rule", "strategy", "pitfall", "anti-pattern", "domain", "note")
SOURCES = ("owner-correction", "run-experience", "seed")
MAX_PER_SCOPE = 12
RETIRE_BELOW = 0.3

EMPTY = {
    "version": 3,
    "updated": str(date.today()),
    "owner_profile": "",
    "lessons": [],
}


# -- storage -------------------------------------------------------------

def load():
    if not os.path.exists(PLAYBOOK):
        return dict(EMPTY)
    with open(PLAYBOOK, "r", encoding="utf-8") as f:
        txt = f.read().strip()
    if not txt:
        return dict(EMPTY)
    pb = json.loads(txt)
    pb.setdefault("lessons", [])
    pb.setdefault("version", 3)
    return pb


def save(pb):
    pb["updated"] = str(date.today())
    os.makedirs(os.path.dirname(PLAYBOOK), exist_ok=True)
    tmp = PLAYBOOK + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(pb, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, PLAYBOOK)


def find(pb, lesson_id):
    for l in pb["lessons"]:
        if l.get("id") == lesson_id:
            return l
    return None


# -- helpers -------------------------------------------------------------

def slug(text, taken):
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    base = "-".join(base.split("-")[:6]) or "lesson"
    out, n = base, 2
    while out in taken:
        out, n = "%s-%d" % (base, n), n + 1
    return out


def words(text):
    return set(re.findall(r"[a-z]{4,}", text.lower()))


def overlap(a, b):
    """Jaccard similarity on content words - cheap near-duplicate detection."""
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / float(len(wa | wb))


def active(pb, scope=None):
    out = [l for l in pb["lessons"] if not l.get("retired")]
    if scope and scope != "*":
        out = [l for l in out if l.get("scope") in (scope, "*")]
    return sorted(out, key=lambda l: -l.get("confidence", 0))


# -- commands ------------------------------------------------------------

def cmd_show(args):
    pb = load()
    lessons = pb["lessons"] if args.all else active(pb, args.scope)
    if args.all:
        lessons = sorted(lessons, key=lambda l: -l.get("confidence", 0))

    if pb.get("owner_profile"):
        print("# Owner: %s\n" % pb["owner_profile"])

    if not lessons:
        print("# No lessons yet. This is the first run.")
        return

    print("# Apply these before proposing a plan (%d lessons):\n" % len(lessons))
    by_cat = {}
    for l in lessons:
        by_cat.setdefault(l.get("category", "note"), []).append(l)

    for cat in CATEGORIES:
        group = by_cat.get(cat)
        if not group:
            continue
        print("## %s" % cat)
        for l in group:
            flag = " [RETIRED]" if l.get("retired") else ""
            print("- (%.2f) [%s] %s%s" % (
                l.get("confidence", 0), l.get("scope", "*"), l["lesson"], flag))
            print("    id: %s | why: %s" % (l["id"], l.get("evidence", "")))
        print("")


def cmd_learn(args):
    pb = load()

    if args.category not in CATEGORIES:
        sys.exit("category must be one of: %s" % ", ".join(CATEGORIES))
    if args.source not in SOURCES:
        sys.exit("source must be one of: %s" % ", ".join(SOURCES))

    # Does something already cover this? Strengthen rather than duplicate.
    for l in pb["lessons"]:
        if l.get("retired"):
            continue
        if overlap(l["lesson"], args.lesson) >= 0.55:
            l["confidence"] = min(0.95, l.get("confidence", 0.5) + 0.05)
            l["last_confirmed"] = str(date.today())
            ev = l.get("evidence", "")
            if args.evidence not in ev:
                l["evidence"] = (ev + " | also: " + args.evidence).strip(" |")
            save(pb)
            print("Existing lesson '%s' already covers this - strengthened to %.2f "
                  "instead of adding a duplicate." % (l["id"], l["confidence"]))
            return

    conf = args.confidence
    if conf is None:
        conf = {"rule": 0.9, "anti-pattern": 0.9, "strategy": 0.7,
                "pitfall": 0.7, "domain": 0.7, "note": 0.5}[args.category]

    taken = set(l["id"] for l in pb["lessons"])
    entry = {
        "id": args.id or slug(args.lesson, taken),
        "category": args.category,
        "scope": args.scope,
        "lesson": args.lesson,
        "confidence": round(float(conf), 2),
        "evidence": args.evidence,
        "source": args.source,
        "added": str(date.today()),
        "last_confirmed": str(date.today()),
        "retired": False,
    }
    pb["lessons"].append(entry)

    trimmed = enforce_cap(pb, args.scope)
    save(pb)
    print("Learned '%s' (%s, %s, confidence %.2f)."
          % (entry["id"], entry["category"], entry["scope"], entry["confidence"]))
    if trimmed:
        print("Growth cap reached for scope '%s' - retired: %s"
              % (args.scope, ", ".join(trimmed)))


def enforce_cap(pb, scope):
    """Keep the playbook from becoming a swamp. Retires weakest over the cap."""
    in_scope = [l for l in pb["lessons"]
                if not l.get("retired") and l.get("scope") == scope]
    if len(in_scope) <= MAX_PER_SCOPE:
        return []
    in_scope.sort(key=lambda l: l.get("confidence", 0))
    trimmed = []
    for l in in_scope[:len(in_scope) - MAX_PER_SCOPE]:
        if l.get("source") == "owner-correction":
            continue          # never auto-retire an explicit owner correction
        l["retired"] = True
        trimmed.append(l["id"])
    return trimmed


def cmd_confirm(args):
    pb = load()
    l = find(pb, args.id)
    if not l:
        sys.exit("No lesson with id '%s'. Run: playbook.py list" % args.id)
    before = l.get("confidence", 0.5)
    l["confidence"] = round(min(0.95, before + 0.03), 2)
    l["last_confirmed"] = str(date.today())
    if l.get("retired") and l["confidence"] >= RETIRE_BELOW:
        l["retired"] = False
        print("Un-retired '%s' - it held up this time." % l["id"])
    save(pb)
    print("Confirmed '%s': %.2f -> %.2f" % (l["id"], before, l["confidence"]))


def cmd_contradict(args):
    pb = load()
    l = find(pb, args.id)
    if not l:
        sys.exit("No lesson with id '%s'. Run: playbook.py list" % args.id)
    before = l.get("confidence", 0.5)
    l["confidence"] = round(before * 0.6, 2)
    l["evidence"] = (l.get("evidence", "") +
                     " | CONTRADICTED %s: %s" % (date.today(), args.evidence)).strip(" |")
    msg = "Contradicted '%s': %.2f -> %.2f" % (l["id"], before, l["confidence"])
    if l["confidence"] < RETIRE_BELOW:
        if l.get("source") == "owner-correction":
            msg += " - below the retire threshold, but it came from an owner " \
                   "correction, so flagging rather than retiring. Ask them."
        else:
            l["retired"] = True
            msg += " - retired (entry kept; a documented dead end is worth keeping)."
    save(pb)
    print(msg)
    print("Tell the user in one line that this lesson was contradicted today.")


def cmd_list(args):
    pb = load()
    if not pb["lessons"]:
        print("(empty)")
        return
    for l in sorted(pb["lessons"], key=lambda x: -x.get("confidence", 0)):
        print("%-38s %.2f  %-13s %-6s %s"
              % (l["id"], l.get("confidence", 0), l.get("category", "?"),
                 l.get("scope", "*"), "RETIRED" if l.get("retired") else ""))


# -- cli -----------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("show", help="print active lessons")
    s.add_argument("--scope", default="*")
    s.add_argument("--all", action="store_true")
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("learn", help="add or strengthen a lesson")
    s.add_argument("--category", required=True, choices=CATEGORIES)
    s.add_argument("--lesson", required=True)
    s.add_argument("--evidence", required=True)
    s.add_argument("--scope", default="*")
    s.add_argument("--source", default="run-experience", choices=SOURCES)
    s.add_argument("--confidence", type=float, default=None)
    s.add_argument("--id", default=None)
    s.set_defaults(func=cmd_learn)

    s = sub.add_parser("confirm", help="lesson held up in practice")
    s.add_argument("id")
    s.set_defaults(func=cmd_confirm)

    s = sub.add_parser("contradict", help="reality disagreed with the lesson")
    s.add_argument("id")
    s.add_argument("--evidence", required=True)
    s.set_defaults(func=cmd_contradict)

    s = sub.add_parser("list", help="terse listing")
    s.set_defaults(func=cmd_list)

    args = p.parse_args()
    if not getattr(args, "func", None):
        p.print_help()
        sys.exit(0)
    args.func(args)


if __name__ == "__main__":
    main()
