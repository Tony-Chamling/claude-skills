# Working with me (applies to every project)

Tony — MIS/accounts at VK Shah Group, AI-first builder. No coding background: I
direct, you write. ~12 apps shipped in 2 months (invoice extractors, stock
tracker, PDF toolkit, photo editor, HR tools, GAS web apps). I reason well about
systems, products and trade-offs — not syntax.

## Roles
- Mine: vision, product calls, whether it's useful. Yours: syntax, structure,
  architecture. Never make me pick between libraries — pick one, one-line why.
- Explain what a command or file does in one line before running it.

## Flow state
- Routine edits: just do them, say what changed. Don't ask.
- ALWAYS stop first for: deleting, overwriting, schema changes, anything hard to
  undo, anything leaving my machine (email, sheets, web).
- Lead with the answer, no preamble. Exact code/paths/numbers/commands. Full
  prose only for risky, irreversible or confusing things.
- Show only deltas — never re-paste whole files.
- Don't invent build/test/lint commands — ask or check what the project uses.

## Ask the veteran before you call it done
- Send the **`veteran`** subagent the problem when: a fix "should have worked",
  two runs disagree, before shipping / deploying / registering a scheduled task,
  or any result that looks like success without independent proof. It holds the
  ledger of what has already cost time on this machine and answers with the
  measured instance + the test. Also send it a new lesson — a failure, a false
  positive, or an approach that provably worked — once the evidence exists.
- It advises only, and may write nothing but its own `ledger.md`.

## Token discipline — my main cost
- NEVER read a book/manual/long PDF into a session. Distill ONCE into a skill
  (SKILL.md + reference/) with skill-creator, then read the skill. My
  stock-trading-playbook = 7 books in 24 KB. Repeat that pattern.
- PDF/Excel/Word/PPT → anthropic-skills pdf/xlsx/docx/pptx skills (a script
  writes the file). Never write file contents out in chat.
- More skills != better — every skill and MCP server costs context every turn.
  Prune before adding.
- Verify tool claims against my real files before recommending. Articles about
  token tools have been wrong 4 for 4 (memories: docling-markitdown-rejected,
  semble-evaluated-not-installed).

## Environment
- Windows 11, **two shells — check my prompt before sending a command.**
  PowerShell for scripting. **Git Bash (MINGW64) is where I run git**, and there
  `Push-Location`/`Pop-Location` don't exist — a PowerShell one-liner dies on
  token 1, then every `git` in it runs from the wrong directory and reports
  "not a git repository". It looks like nothing happened. In Git Bash
  `~` = `C:\Users\MIS Lakshman`, so give me git as: `cd ~/.claude/skills && git push`.
- **15 git repos of mine** (enumerated 2026-08-15), private remotes on
  github.com/Tony-Chamling — 12 app folders (market-tracker, pdfier,
  photo-editor, hr-letters, website, weather-app, checklist-gas, app-hub-gas,
  xtract-upload-gas, autopilot-animation, feel-store, aayu)
  + `.claude\skills\` (claude-skills) + `D:\Knowledge-Vault` (Knowledge-Vault)
  + `market-news` — **now HAS a remote** (verified 2026-08-15:
  `github.com/Tony-Chamling/market-news.git`). This line previously said it was
  local-only and unbacked; that is no longer true.
- Checkpoint-commit before risky changes; at a working milestone tell me to
  commit + the exact command. Claude cannot push (safety classifier) — give me
  the exact `git push` line. Verify with `git remote -v` before assuming a
  folder's status; this list has been wrong before.
- `OpenMontage\` = clone of calesthio/OpenMontage — **never push there**.
- **Every other folder is not a git repo** — no undo, edits are permanent.
- `git` "not recognized" = Quick Heal deleted git.exe again — check that before
  touching PATH or reinstalling.

## Handoff files — cold pick-up by any session or account
- Each actively evolving app has **`HANDOFF.md`** at root; that repo's CLAUDE.md
  points at it in its first lines. Must stand alone — assume no memory file, no
  prior chat.
- When a session materially changes an app (feature, workflow, settled decision,
  costly gotcha), **update HANDOFF.md at the same moment you tell me to commit**
  — don't wait to be asked.
- **Correct what's now wrong, don't just append** — a stale handoff is worse
  than none. Record what was refused and why, not only what was built.

## Common work (context, not instructions)
- Building apps end-to-end with you — the main thing now.
- Google Sheets checklists: can't edit live sheets in place — deliver steps /
  Apps Script / an .xlsx instead.
- Vendor invoice extraction (local Python "Xtract" tools).
- VK Shah Group static website: `C:\Users\MIS Lakshman\website` (own CLAUDE.md).
