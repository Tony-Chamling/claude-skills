"""verify_all.py - one command that re-proves the kautilya-playbook after any change.

Checks, in order:
  0. SELF-TEST: every check must be able to say NO before its YES is trusted
     (a nonsense term must be MISSING, a copied source passage must be flagged).
  1. Mechanics: no UTF-8 BOM, SKILL.md starts with '---', reference files start with '# '
     and contain '## Decision rules', SKILL.md links resolve, sizes (warn > 16 KB).
  2. Copying: no run of >= 12 words shared with the source translation.
  3. Terms: words the translation does NOT use (warn, with line, so a human judges context).

Usage (Git Bash):  python scripts/verify_all.py
                   (the PYTHONIOENCODING=utf-8 prefix this line used to carry is no longer
                   needed - the script sets its own stdout encoding below.)
Source text:       KAUTILYA_WORK env var, default C:\\Users\\MIS Lakshman\\book-forge-work\\kautilya-playbook
                   (full_text.txt = the extracted Shamasastry 1915 translation; re-create with
                   book-forge scripts/extract.py from the PDF if it is ever lost).
Exit code 1 on any FAIL.
"""
import glob
import os
import re
import sys
import unicodedata

# A Windows console is cp1252, and every WARN and FAIL line below quotes text straight
# out of the .md files -- which carry arrows and accented terms. Printing one raised
# UnicodeEncodeError *after* all the checks had already passed, so `sys.exit(0)` at the
# bottom never ran and a HEALTHY skill reported exit 1 (measured 2026-09-25). The error
# path was the crashing path: the louder the run, the likelier it died. Nine other
# scripts in this library already do exactly this; these three were the holdouts.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("KAUTILYA_WORK", r"C:\Users\MIS Lakshman\book-forge-work\kautilya-playbook")
SRC = os.path.join(WORK, "full_text.txt")
N = 12
NOT_IN_TRANSLATION = ["upadh", "akshapatala", "vijigi", "tantrayukti", "prabhavas",
                      "utsahas", "bahudantiputra", "bahumukhya"]

fails = []
warns = []


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def words(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).split()


if not os.path.exists(SRC):
    print("FAIL source text not found:", SRC)
    print("     Re-extract: python <book-forge>/scripts/extract.py <Arthashastra PDF> --out", WORK)
    sys.exit(2)

raw = open(SRC, encoding="utf-8").read()
src_words = words(raw)
grams = set(" ".join(src_words[i:i + N]) for i in range(len(src_words) - N + 1))
src_fold = " ".join(fold(l).strip() for l in raw.split("\n"))


def shared_runs(text):
    w = words(text)
    runs, i = [], 0
    while i <= len(w) - N:
        if " ".join(w[i:i + N]) in grams:
            j = i + N
            while j < len(w) and " ".join(w[j - N + 1:j + 1]) in grams:
                j += 1
            runs.append(" ".join(w[i:j]))
            i = j
        else:
            i += 1
    return runs


# 0. Self-test: prove the checks can say NO and YES
control_copy = " ".join(src_words[50000:50030])
if not shared_runs(control_copy):
    fails.append("SELF-TEST copy check failed to flag a 30-word source passage")
if shared_runs("the quick brown fox jumps over the lazy dog while the treasurer counts coins twice daily"):
    fails.append("SELF-TEST copy check flagged invented text")
if fold("zzqxkautilyaqq") in src_fold:
    fails.append("SELF-TEST term check found a nonsense word")
if fold("vártá") not in src_fold:
    fails.append("SELF-TEST term check missed an accented real term (varta)")
print("0 self-test:", "PASS" if not fails else "FAIL")

# 1-3. Every file
files = [os.path.join(SKILL_DIR, "SKILL.md"), os.path.join(SKILL_DIR, "issues-log.md")] + \
    sorted(glob.glob(os.path.join(SKILL_DIR, "reference", "*.md")))
for path in files:
    name = os.path.relpath(path, SKILL_DIR)
    b = open(path, "rb").read()
    text = b.decode("utf-8", errors="replace")
    if b[:3] == b"\xef\xbb\xbf":
        fails.append(name + ": UTF-8 BOM (harness ignores a SKILL.md with a BOM)")
    if name == "SKILL.md" and not text.startswith("---"):
        fails.append(name + ": does not start with ---")
    if name.startswith("reference"):
        if not text.startswith("# "):
            fails.append(name + ": first line is not a '# ' title")
        if "## Decision rules" not in text:
            fails.append(name + ": no '## Decision rules' section")
    if len(b) > 16000:
        warns.append("%s: %d bytes (> 16 KB; consider splitting the theme)" % (name, len(b)))
    for run in shared_runs(text):
        fails.append("%s: %d-word run shared with the source: %s" % (name, len(run.split()), run[:120]))
    for ln_no, line in enumerate(text.split("\n"), 1):
        f = fold(line)
        for t in NOT_IN_TRANSLATION:
            if t in f:
                warns.append("%s:%d uses '%s' (not in this translation) - OK only if labelled so: %s"
                             % (name, ln_no, t, line.strip()[:100]))

# SKILL.md links
skill_md = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
for link in re.findall(r"\]\(([^)]+\.md)\)", skill_md):
    if not os.path.exists(os.path.join(SKILL_DIR, link)):
        fails.append("SKILL.md link does not resolve: " + link)

print("1-3 files checked:", len(files))
for w in warns:
    print("WARN", w)
for f in fails:
    print("FAIL", f)
print("RESULT:", "FAIL (%d)" % len(fails) if fails else "PASS", "| warnings:", len(warns))
sys.exit(1 if fails else 0)
