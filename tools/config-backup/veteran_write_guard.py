"""PreToolUse guard: the veteran subagent may write ONLY its ledger.

Charter (veteran.md): "You may write to ledger.md and nothing else."
Prose does not enforce. This does.
"""
import json, sys, os

LEDGER = os.path.normcase(os.path.abspath(
    r"C:\Users\MIS Lakshman\.claude\skills\tools\veteran\ledger.md"))
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


raw = sys.stdin.read()
try:
    d = json.loads(raw)
except Exception as e:
    # fail LOUD, not open: a guard that exits 0 on bad input is decorative
    deny("veteran_write_guard could not parse hook input (%s). "
         "Refusing the write rather than allowing it unchecked." % e)

# TEMP diagnostic: record which keys the real payload carries
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "_payload_keys.log"), "a", encoding="utf-8") as _f:
        _f.write(repr(sorted(d.keys())) + " | tool=" + str(d.get("tool_name"))
                 + " | agentish=" + repr({k: v for k, v in d.items()
                    if "agent" in k.lower() or "sub" in k.lower()}) + "
")
except Exception:
    pass

if d.get("tool_name") not in WRITE_TOOLS:
    sys.exit(0)

path = (d.get("tool_input") or {}).get("file_path") or ""
agent = str(d.get("agent_name") or d.get("subagent_type")
            or d.get("agent_type") or d.get("agent") or "").lower()

if agent == "veteran":
    if not path:
        deny("veteran charter: write with no file_path — refused.")
    if os.path.normcase(os.path.abspath(path)) != LEDGER:
        deny("veteran charter: may write ONLY "
             "skills/tools/veteran/ledger.md. Blocked: " + path)
sys.exit(0)
