"""term_check.py - is this term / phrase / name really in the translation? (accent-insensitive)

Usage (Git Bash):  PYTHONIOENCODING=utf-8 python scripts/term_check.py "term" "a phrase" ...
Prints hit count and first source line; MISSING = zero hits. Always include one nonsense
word as a control - if it is not MISSING, the check is broken.
Source: KAUTILYA_WORK env var, default C:\\Users\\MIS Lakshman\\book-forge-work\\kautilya-playbook\\full_text.txt
"""
import os
import sys
import unicodedata

WORK = os.environ.get("KAUTILYA_WORK", r"C:\Users\MIS Lakshman\book-forge-work\kautilya-playbook")
SRC = os.path.join(WORK, "full_text.txt")


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


if not os.path.exists(SRC):
    sys.exit("source text not found: " + SRC)
lines = [fold(l) for l in open(SRC, encoding="utf-8").read().split("\n")]
joined = " ".join(l.strip() for l in lines)
missing = 0
for term in sys.argv[1:]:
    t = fold(term)
    n = joined.count(t)
    first = next((i + 1 for i, l in enumerate(lines) if t in l), None)
    missing += n == 0
    where = ("first line %d" % first) if first else ("MISSING" if n == 0 else "spans a line break")
    print("%-34s %5d  %s" % (term, n, where))
print("MISSING_TOTAL", missing)
