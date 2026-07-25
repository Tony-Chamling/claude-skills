# One-time project setup (do once, saves forever)

Apply top to bottom — ordered by payoff. Each block is independent; apply only what the audit flagged and the user approved.

## 1. Deny-list secrets and junk

Merge into `<project>\.claude\settings.json` (create the folder/file if missing; if the file exists, merge — don't overwrite other keys). A ready-to-copy full template is in [assets/settings.template.json](../assets/settings.template.json).

```json
{
  "permissions": {
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./node_modules/**)",
      "Read(./dist/**)",
      "Read(./build/**)",
      "Read(./coverage/**)",
      "Read(./**/*.min.js)",
      "Read(./*.lock)",
      "Read(./package-lock.json)",
      "Read(./__pycache__/**)",
      "Read(./.venv/**)"
    ]
  }
}
```

Why: secrets become physically unreadable (a denied Read fails at the permission layer — the model never sees the content), and minified/lockfile/vendored junk costs zero tokens forever. One careless `node_modules` read can burn 100K+ tokens. Never deny actual source folders — that just forces workarounds.

## 2. Hook that blocks huge reads

One careless full read of a 20,000-line dump ≈ 200K tokens — most of a context window, gone. The hook makes that physically impossible and tells Claude what to do instead (it pivots to grep on its own).

1. Copy [scripts/big_read_guard.py](../scripts/big_read_guard.py) to `<project>\.claude\hooks\big_read_guard.py`
2. Wire it in `<project>\.claude\settings.json`:

**Order matters — script first, wiring second.** A wired hook with a missing script makes Python exit with code 2 ("can't open file"), and 2 is the *block* code — every Read in the project gets blocked with a confusing error. The full [settings template](../assets/settings.template.json) includes this wiring, so put the script in place before copying the template.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Read",
        "hooks": [
          { "type": "command", "command": "python .claude/hooks/big_read_guard.py" }
        ]
      }
    ]
  }
}
```

mac/linux: use `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/big_read_guard.py"`.

How it works: exit code 2 blocks the tool call and feeds stderr back to Claude as guidance. Reads that pass a `limit` ≤ 500 lines are allowed through — partial reads of big files are exactly the right behavior, so the guard must not punish them. Images and PDFs are exempt too: they aren't line-based text (the Read tool handles them specially), and blocking them would break legitimate work like reading invoice PDFs. Requires Python on PATH (check with `python --version` before wiring; if missing, skip this fix and rely on #4).

## 3. Compress a bloated CLAUDE.md

Trigger: CLAUDE.md over ~300 words of prose. It rides along in **every session, every turn** — filler here is the most expensive filler in the project.

Method — maximum information density, "most bits in fewest tokens":
1. Read the current CLAUDE.md. Keep **every rule and fact**; cut pleasantries, justifications, repeated sentiments, corporate filler. Paragraphs become bullets.
2. Write the result to `CLAUDE.compressed.md` (never straight over the original).
3. Show a table: words before/after, est. tokens before/after (words × 1.3), % saved. Typical: 60–70%.
4. Ask the user to compare; replace the original only on approval.

Example of the density level to aim for:
> Before (54 words): "We use two spaces for indentation in all of our JavaScript and TypeScript files. Please do not use tabs, and please do not use four spaces. It should always be two spaces. We prefer single quotes for strings in JavaScript and TypeScript, rather than double quotes…"
>
> After (12 words): "- JS/TS: 2-space indent, single quotes (double only to avoid escaping)."

## 4. Frugality + output rules (paste-in block)

Append to CLAUDE.md — five lines that shape every future session:

```markdown
## Context rules
- Grep/glob to locate, then read only the relevant region; max 3 files before summarizing findings and checking scope.
- Never read generated files, lockfiles, fixtures, or logs whole — extract with filters.
- Minimal prose: bullets, no preamble or recap, no explanation after code unless there is risk or ambiguity.
- Do not restate known context; go straight to deltas. If prior context matters, cite where it was established.
```

Why each line pays:
- **Grep-first / max 3 files** — in a 15-module repo this is the difference between reading 2 files and reading 15 (proven in the source demo: found a one-line bug reading only `cart.js` + `discounts.js`).
- **Terseness** — output tokens are ~5× input price; every pleasantry and "Let me know if…" is billed at the premium rate. Cuts output roughly in half.
- **No-restate** — without it, models re-summarize your own brief back to you between every deliverable in a session.

## Verify the setup

After applying: ask Claude (in that project) to read `.env` — it must be denied. Ask it to read the biggest file whole — the hook must block with the "use grep/head" message. Show the user both refusals; that's the proof it works.
