"""PreToolUse guard: restrict a subagent's writes to a single allowed file.

The veteran's charter (veteran.md) says it "may write to ledger.md and nothing
else." That was prose only; its frontmatter grants Write and Edit globally.
This enforces it in the harness.

Keys on `agent_type`, verified against real captured payloads 2026-08-19:
a subagent write carries agent_type + agent_id; main-session writes carry no
agent key at all, so the main thread is never affected.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DENYLOG = os.path.join(HERE, "_denied.log")


def norm(p):
    return os.path.normcase(os.path.abspath(p))


LEDGER = norm(r"C:\Users\MIS Lakshman\.claude\skills\tools\veteran\ledger.md")

# agent_type -> the ONLY path that agent may write.
GUARDED = {
    "veteran": LEDGER,
}

WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def deny(reason):
    try:
        with open(DENYLOG, "a", encoding="utf-8") as f:
            print(reason, file=f)
    except Exception:
        pass
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    try:
        d = json.loads(sys.stdin.read())
    except Exception as e:
        deny("veteran_write_guard could not parse hook input (%s). "
             "Refusing the write rather than allowing it unchecked." % e)

    if d.get("tool_name") not in WRITE_TOOLS:
        sys.exit(0)

    agent = str(d.get("agent_type") or d.get("agent_name")
                or d.get("subagent_type") or "").lower()
    if agent not in GUARDED:
        sys.exit(0)

    allowed = GUARDED[agent]
    path = (d.get("tool_input") or {}).get("file_path") or ""
    if not path:
        deny("%s charter: write with no file_path - refused." % agent)
    if norm(path) != allowed:
        deny("%s charter: may write ONLY %s. Blocked: %s"
             % (agent, allowed, path))
    sys.exit(0)


main()
