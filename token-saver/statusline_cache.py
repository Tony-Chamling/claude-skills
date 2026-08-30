#!/usr/bin/env python3
"""Append a prompt-cache segment to the claude-statusbar status line.

Claude Code pipes one JSON object to the status line command on stdin. This
wrapper reads that object, forwards it verbatim to `cs render`, then appends
the prompt-cache numbers that claude-statusbar 3.40.1 does not know about:
hit ratio, tokens already lost to re-caching, and what a cold resume costs.

The `prompt_cache` object requires Claude Code 2.1.251 or later and is absent
until the main conversation's first API response, so absence is normal and the
wrapper degrades to plain `cs render` output whenever it cannot find the field.

Why a wrapper and not a patch: claude-statusbar is a third-party pip package in
site-packages. Editing it there is discarded by the next `pip install -U`.

Everything crosses the process boundary as bytes on purpose. Passing
text=True here would hand cp1252 the status bar's glyphs and lose the output.
"""

import json
import os
import subprocess
import sys

CS_BIN = os.environ.get(
    "CS_BIN",
    os.path.expanduser("~/AppData/Roaming/Python/Python314/Scripts/cs.exe"),
)

# Below this hit ratio the segment turns red: the session is paying to rebuild
# a cache it should be reading from.
LOW_HIT_RATIO = 0.70

DIM = "\x1b[38;5;245m"
RED = "\x1b[38;5;203m"
YELLOW = "\x1b[38;5;179m"
RESET = "\x1b[0m"


def human(n):
    """Render a token count compactly: 310200 -> 310.2k, 1_500_000 -> 1.5M."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return None
    if n >= 1_000_000:
        return "{:.1f}M".format(n / 1_000_000)
    if n >= 1_000:
        return "{:.1f}k".format(n / 1_000)
    return "{:.0f}".format(n)


def build_segment(pc):
    """Build the cache segment from a `prompt_cache` object, or None."""
    if not isinstance(pc, dict):
        return None

    parts = []
    # Severity decides the colour at the end. A poor hit ratio outranks a cold
    # cache: a cold cache is about to be paid for once, a poor ratio is being
    # paid for every turn.
    severity = 0

    ratio = pc.get("hit_ratio")
    if isinstance(ratio, (int, float)):
        parts.append("cache {:.0f}%".format(ratio * 100))
        if ratio < LOW_HIT_RATIO:
            severity = max(severity, 2)
    elif pc.get("caching_observed") is False:
        parts.append("cache off")
        severity = max(severity, 1)

    misses = pc.get("misses")
    if isinstance(misses, int) and misses > 0:
        parts.append("{} miss".format(misses))

    # Tokens this session has already spent rebuilding the cache.
    burned = human(pc.get("miss_recache_tokens"))
    if burned:
        parts.append("re-cache " + burned)

    # What resuming from cold would cost right now. This is the number that
    # answers "is /clear cheap at this moment?".
    cold = human(pc.get("recache_tokens_if_cold"))
    if cold:
        parts.append("cold " + cold)

    if pc.get("warm") is False:
        parts.append("COLD")
        severity = max(severity, 1)

    ttl = pc.get("ttl")
    if ttl:
        parts.append(str(ttl))

    if not parts:
        return None
    colour = (DIM, YELLOW, RED)[severity]
    return colour + "  " + " · ".join(parts) + RESET


def run_cs(raw):
    """Run `cs render` with the original payload. Returns bytes, or None."""
    # Without this, cs render dies on its own glyphs: Python defaults stdout to
    # cp1252 here and the first emoji raises UnicodeEncodeError, so the status
    # bar renders nothing at all. Verified: exit 1 and zero bytes without it,
    # exit 0 and 2618 bytes with it.
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        proc = subprocess.run(
            [CS_BIN, "render"],
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 and not proc.stdout:
        return None
    return proc.stdout


def main():
    raw = sys.stdin.buffer.read()

    base = run_cs(raw)
    if base is None:
        base = b""

    segment = None
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
        segment = build_segment(data.get("prompt_cache"))
    except (ValueError, AttributeError):
        segment = None

    text = base.decode("utf-8", "replace").rstrip("\n")

    if segment:
        # Append to the last rendered line so the segment sits on the bottom
        # row of a multi-line status bar rather than starting a new one. When
        # cs render produced nothing, the segment stands alone rather than
        # being dropped -- a broken status bar should still show the numbers.
        lines = text.split("\n") if text else [""]
        lines[-1] = lines[-1] + segment
        text = "\n".join(lines)

    if not text:
        return

    sys.stdout.buffer.write(text.encode("utf-8", "replace"))
    sys.stdout.buffer.write(b"\n")


if __name__ == "__main__":
    main()
