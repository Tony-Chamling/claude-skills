#!/usr/bin/env python3
"""PreToolUse hook: block full Read calls on files over LIMIT lines.

Partial reads (a `limit` parameter <= LIMIT) pass through — reading a specific
region of a big file is exactly the right behavior and must not be punished.
Exit code 2 blocks the tool call; stderr is fed back to Claude as guidance.
"""
import json, sys, os

LIMIT = 500  # lines; adjust per project if genuinely needed

data = json.loads(sys.stdin.read().lstrip("﻿"))  # BOM-tolerant (Windows shells)
ti = data.get("tool_input") or {}
path = ti.get("file_path", "")

# Images and PDFs aren't line-based text: the Read tool renders them specially
# (PDFs via a bounded `pages` param), and counting newline bytes in binary data
# gives meaningless numbers. Blocking them breaks legitimate work (e.g. invoices).
BINARY_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf"}
if os.path.splitext(path)[1].lower() in BINARY_EXTS:
    sys.exit(0)

# A bounded partial read is fine regardless of file size.
try:
    if ti.get("limit") is not None and int(ti["limit"]) <= LIMIT:
        sys.exit(0)
except (TypeError, ValueError):
    pass

try:
    n = sum(1 for _ in open(path, "rb"))
except Exception:
    sys.exit(0)  # unreadable/missing: let the Read tool produce its own error

if n > LIMIT:
    print(f"BLOCKED: {os.path.basename(path)} is {n} lines (limit {LIMIT}). "
          f"Use Grep to locate what you need, or Read with offset/limit for a specific region, "
          f"or explain to the user why a full read is required.",
          file=sys.stderr)
    sys.exit(2)

sys.exit(0)
