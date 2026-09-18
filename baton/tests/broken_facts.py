# Deliberately wrong facts.py: ignores the session id and dumps the newest transcript by mtime
# (the context-cost.ps1 bug). Proves test_facts.py can say NO:
#   BATON_FACTS=tests/broken_facts.py python tests/test_facts.py   -> must report FAILED (26 on 2026-09-14)
import glob
import os

root = os.environ.get("BATON_PROJECTS_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "projects")
files = sorted(glob.glob(os.path.join(root, "*", "*.jsonl")), key=os.path.getmtime)
print("=== BATON FACTS ===")
if files:
    with open(files[-1], encoding="utf-8", errors="replace") as handle:
        print(handle.read()[:2000])
