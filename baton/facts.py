"""Hard facts from ONE Claude Code session transcript, for the /baton skill.

Usage:  python facts.py <full-session-id>

Always exits 0 and never guesses: exact <id>.jsonl, or one line 'FACTS UNAVAILABLE: <reason>'.
Why exit 0: a failing !`command` aborts the whole skill, and a baton written from the
conversation alone beats no baton. Why an exact id: picking transcripts by timestamp chose
the wrong session three different ways in context-cost.ps1.
Stdlib only. BATON_PROJECTS_DIR overrides ~/.claude/projects (tests only).
"""
import glob
import json
import os
import re
import sys
from datetime import datetime

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
GIT = re.compile(r"\bgit\b.*?\b(commit|push|reset|checkout|merge|rebase|revert|stash|tag|init|clone)\b"
                 r"|\bgh\s+(pr|repo|release)\s+(create|merge|delete|edit)\b")
EDIT_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
SHELL_TOOLS = ("Bash", "PowerShell")
DENIED = ("doesn't want to proceed", "tool use was rejected")
HARNESS_TAGS = ("<local-command", "<system-reminder", "<bash-stdout", "<bash-stderr", "<task-notification")
HARD_CAP = 13000
BUDGET = {"prompts": 5000, "answers": 1500, "denied": 800, "files": 1500,
          "git": 1000, "runs": 1000, "errors": 1600}


def unavailable(reason):
    print("FACTS UNAVAILABLE: " + reason)


def num(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def flat(value, limit):
    """One line, whitespace collapsed, clipped in the middle so the end survives."""
    text = " ".join(str(value).split())
    if len(text) <= limit:
        return text
    head = (limit * 7) // 10
    return text[:head] + " ... " + text[len(text) - max(limit - head - 5, 0):]


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    if isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif block.get("type") == "image":
                parts.append("[image]")
    return " ".join(parts)


def gist(args):
    if not isinstance(args, dict):
        return ""
    for key in ("command", "file_path", "notebook_path", "url", "pattern", "description", "skill", "query"):
        if args.get(key):
            return flat(args[key], 110)
    return flat(json.dumps(args, ensure_ascii=False), 80)


def local_time(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError, AttributeError):
        return str(stamp)[:16]


def typed_prompt(entry, content):
    """What the user typed, or None for lines the harness injected."""
    if entry.get("isMeta") or entry.get("isCompactSummary"):
        return None
    if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return None
    text = text_of(content).strip()
    if not text or text.startswith("[Request interrupted"):
        return None
    if "<command-name>" in text[:400]:
        name = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        return (name.group(1).strip() + " " + (args.group(1).strip() if args else "")).strip() if name else None
    if text.startswith(HARNESS_TAGS):
        return None
    return text


def on_assistant(s, message, content, seen, uses, git_rows):
    usage, mid = message.get("usage"), message.get("id")
    if isinstance(usage, dict) and mid and mid not in seen:
        seen.add(mid)  # every content block repeats the same usage; count each API call once
        size = (num(usage.get("input_tokens")) + num(usage.get("cache_read_input_tokens"))
                + num(usage.get("cache_creation_input_tokens")))
        if size:
            s["calls"] += 1
            s["context"] = size
    if not isinstance(content, list):
        return
    for block in content:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        name, args, tid = str(block.get("name")), block.get("input"), block.get("id")
        uses[tid] = (name, args)
        if not isinstance(args, dict):
            continue
        if name in EDIT_TOOLS:
            path = str(args.get("file_path") or args.get("notebook_path") or "?")
            counts = s["files"].pop(path, {})
            counts[name] = counts.get(name, 0) + 1
            s["files"][path] = counts  # re-inserted, so dict order = most recently touched last
        elif name == "Skill":
            s["runs"].append(flat("skill %s %s" % (args.get("skill"), args.get("args") or ""), 110))
        elif name in ("Agent", "Task"):
            s["runs"].append(flat("agent %s: %s" % (args.get("subagent_type") or "general", args.get("description") or ""), 110))
        elif name in SHELL_TOOLS and GIT.search(str(args.get("command") or "")):
            row = [flat(args.get("command"), 150), "no result"]
            s["git"].append(row)
            git_rows[tid] = row


def on_result(s, entry, block, uses, git_rows):
    tid = block.get("tool_use_id")
    name, args = uses.get(tid, ("?", {}))
    text = text_of(block.get("content"))
    failed = bool(block.get("is_error"))
    if tid in git_rows:
        git_rows[tid][1] = "error" if failed else "ok"
    if name == "AskUserQuestion":
        extra = entry.get("toolUseResult")
        answers = extra.get("answers") if isinstance(extra, dict) else None
        if isinstance(answers, dict) and answers:
            s["answers"] += [flat(q, 140) + " = " + flat(a, 220) for q, a in answers.items()]
        else:
            s["answers"].append(flat(text, 300))
        return
    if not failed:
        return
    if any(marker in text for marker in DENIED):
        reason = text.split("the user said:", 1)[1] if "the user said:" in text else ""
        s["denied"].append(flat(name + ": " + gist(args) + (" | user said: " + reason if reason.strip() else ""), 220))
        return
    s["error_total"] += 1
    s["errors"].append(flat(name + ": " + gist(args) + " -> " + text, 200))


def parse(path):
    s = {"calls": 0, "context": 0, "cwd": "", "branch": "", "started": "", "bad": 0, "interrupts": 0,
         "compactions": [], "prompts": [], "answers": [], "denied": [], "files": {}, "git": [],
         "runs": [], "errors": [], "error_total": 0}
    seen, uses, git_rows = set(), {}, {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            try:
                entry = json.loads(raw)
            except ValueError:
                s["bad"] += 1
                continue
            if not isinstance(entry, dict) or entry.get("isSidechain"):
                continue
            s["cwd"] = entry.get("cwd") or s["cwd"]
            s["branch"] = entry.get("gitBranch") or s["branch"]
            if not s["started"] and entry.get("timestamp"):
                s["started"] = str(entry["timestamp"])
            kind = entry.get("type")
            if kind == "system" and entry.get("subtype") == "compact_boundary":
                meta = entry.get("compactMetadata") if isinstance(entry.get("compactMetadata"), dict) else {}
                s["compactions"].append("%s@%dk" % (meta.get("trigger", "?"), num(meta.get("preTokens")) // 1000))
                continue
            message = entry.get("message")
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if kind == "assistant":
                on_assistant(s, message, content, seen, uses, git_rows)
            elif kind == "user":
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_result":
                            on_result(s, entry, block, uses, git_rows)
                if text_of(content).strip().startswith("[Request interrupted"):
                    s["interrupts"] += 1
                prompt = typed_prompt(entry, content)
                if prompt:
                    s["prompts"].append(prompt)
    return s


def fit_newest(items, budget):
    kept, used = [], 0
    for item in reversed(items):
        if used + len(item) + 3 > budget:
            break
        kept.append(item)
        used += len(item) + 3
    kept.reverse()
    return kept, len(items) - len(kept)


def section(out, title, items, budget):
    if not items:
        return
    kept, dropped = fit_newest(items, budget)
    out.append("--- %s ---" % title)
    if dropped:
        out.append("[... %d older omitted ...]" % dropped)
    out.extend("- " + item for item in kept)


def render(sid, s):
    comp = "%d (%s)" % (len(s["compactions"]), ", ".join(s["compactions"])) if s["compactions"] else "0"
    out = ["=== BATON FACTS · read from the transcript on disk, complete even after compaction ===",
           "session %s · cwd %s · branch %s · started %s" % (sid, s["cwd"] or "?", s["branch"] or "-",
                                                           local_time(s["started"]) if s["started"] else "?"),
           "%d API calls · context now ~%dk tokens · compactions %s%s%s" % (
               s["calls"], round(s["context"] / 1000.0), comp,
               " · %d interrupted requests" % s["interrupts"] if s["interrupts"] else "",
               " · %d unreadable lines skipped" % s["bad"] if s["bad"] else "")]

    numbered = ["%d. %s" % (i + 1, flat(p, 500)) for i, p in enumerate(s["prompts"])]
    if numbered:
        head = numbered[:2]
        tail, omitted = fit_newest(numbered[2:], BUDGET["prompts"] - sum(len(h) + 3 for h in head))
        out.append("--- USER PROMPTS (%d, oldest first, verbatim but clipped) ---" % len(numbered))
        out.extend(head)
        if omitted:
            out.append("[... %d prompts omitted to fit ...]" % omitted)
        out.extend(tail)

    section(out, "ANSWERS TO QUESTIONS", s["answers"], BUDGET["answers"])
    section(out, "TOOL CALLS THE USER DENIED", s["denied"], BUDGET["denied"])
    files = ["%s (%s)" % (path, ", ".join("%s x%d" % kv for kv in counts.items())) for path, counts in s["files"].items()]
    section(out, "FILES WRITTEN/EDITED (most recent last)", files, BUDGET["files"])
    section(out, "GIT / GH COMMANDS", ["%s [%s]" % (cmd, state) for cmd, state in s["git"]], BUDGET["git"])
    section(out, "SKILLS AND AGENTS RUN (in order)", s["runs"], BUDGET["runs"])
    section(out, "TOOL ERRORS (%d total; an error flag is not a verdict)" % s["error_total"], s["errors"], BUDGET["errors"])
    out.append("=== END BATON FACTS ===")

    text = "\n".join(out)
    if len(text) > HARD_CAP:
        text = text[:HARD_CAP] + "\n[facts truncated at %d chars]\n=== END BATON FACTS ===" % HARD_CAP
    return text


def main(argv):
    sid = argv[1].strip().lower() if len(argv) > 1 else ""
    if not sid:
        return unavailable("no session id was passed")
    if "claude_session_id" in sid or "$" in sid:
        return unavailable("the session id placeholder was not substituted (%s)" % flat(sid, 40))
    if not UUID.match(sid):
        return unavailable("not a session id: %s" % flat(sid, 40))
    root = os.environ.get("BATON_PROJECTS_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "projects")
    hits = glob.glob(os.path.join(root, "*", sid + ".jsonl"))
    if not hits:
        return unavailable("no transcript named %s.jsonl under %s" % (sid, root))
    if len(hits) > 1:
        return unavailable("%d transcripts named %s.jsonl, refusing to guess: %s" % (len(hits), sid, "; ".join(hits)))
    print(render(sid, parse(hits[0])))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main(sys.argv)
    except Exception as exc:  # the skill must still run; say why the facts are missing
        unavailable("facts.py crashed: %s: %s" % (type(exc).__name__, flat(exc, 160)))
    sys.exit(0)
