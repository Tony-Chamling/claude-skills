"""coverage_audit.py - which A-grade lessons from the reader digests does the skill not cite?

Chapter-level counts inflate, so it also writes coverage-detail.md (every A-grade lesson
title per chapter beside the citation count) for a human to judge lesson by lesson.

Usage (Git Bash):  python scripts/coverage_audit.py
Digests: KAUTILYA_WORK env var, default C:\\Users\\MIS Lakshman\\book-forge-work\\kautilya-playbook\\digests
"""
import glob
import os
import re
import sys

# Line 57 prints A-grade lesson titles read straight out of the digests, and it fires ONLY
# on the NOT-CITED branch -- so this crashed exactly when it had a coverage gap to report,
# and stayed silent while coverage was clean. Dormant today at 114/114 cited, which is why
# it was never seen. See verify_all.py for the same class.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("KAUTILYA_WORK", r"C:\Users\MIS Lakshman\book-forge-work\kautilya-playbook")
DIG = os.path.join(WORK, "digests")

ROMANS = ["XIV", "XIII", "XII", "XV", "XI", "X", "VIII", "VII", "VI", "IV", "IX", "V", "III", "II", "I"]
RVAL = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8,
        "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15}
INV = {v: k for k, v in RVAL.items()}
ROM = "(" + "|".join(ROMANS) + ")"
CITE = re.compile(r"\b" + ROM + r"\.(\d+)((?:\s*[-\u2013]\s*(?:" + ROM + r"\.)?\d+)?)")
HEAD_CITE = re.compile(r"\(" + ROM + r"\.(\d+)")
VALUE_A = re.compile(r"^VALUE:\s*A", re.M)

a_items = {}
for path in sorted(glob.glob(os.path.join(DIG, "*.md"))):
    for b in re.split(r"\n(?=### )", open(path, encoding="utf-8").read()):
        if not b.startswith("### ") or not VALUE_A.search(b):
            continue
        head = b.split("\n", 1)[0]
        m = HEAD_CITE.search(head)
        if m:
            key = (RVAL[m.group(1)], int(m.group(2)))
            a_items.setdefault(key, []).append(re.sub(r"\s*\(.*$", "", head[4:]).strip()[:90])

cited, cited_n = {}, {}
files = [os.path.join(SKILL_DIR, "SKILL.md")] + sorted(glob.glob(os.path.join(SKILL_DIR, "reference", "*.md")))
for path in files:
    for m in CITE.finditer(open(path, encoding="utf-8").read()):
        book, start = RVAL[m.group(1)], int(m.group(2))
        cited_n[(book, start)] = cited_n.get((book, start), 0) + 1
        end = start
        if m.group(3):
            n = re.search(r"(\d+)\s*$", m.group(3))
            rb = re.search(ROM + r"\.", m.group(3))
            if n and (not rb or RVAL[rb.group(1)] == book):
                end = int(n.group(1))
        if end < start or end - start > 40:
            end = start
        for ch in range(start, end + 1):
            cited.setdefault((book, ch), set()).add(os.path.basename(path))

print("Chapters with A-grade lessons: %d; cited somewhere: %d" % (len(a_items), sum(k in cited for k in a_items)))
for key in sorted(a_items):
    if key not in cited:
        print("NOT CITED %s.%d (%d A-items): %s" % (INV[key[0]], key[1], len(a_items[key]), "; ".join(a_items[key][:5])))
detail = os.path.join(WORK, "coverage-detail.md")
with open(detail, "w", encoding="utf-8") as fh:
    fh.write("# Coverage detail - A-grade lessons per chapter vs citations\n\n")
    for key in sorted(a_items):
        fh.write("## %s.%d - A-items %d - citations %d - %s\n" % (
            INV[key[0]], key[1], len(a_items[key]), cited_n.get(key, 0), ", ".join(sorted(cited.get(key, []))) or "NOT CITED"))
        fh.writelines("- %s\n" % t for t in a_items[key])
        fh.write("\n")
print("detail:", detail)
