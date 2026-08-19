# Config backup - NOT the source of truth

These are copies. The LIVE files are:

    ~/.claude/settings.json
    ~/.claude/CLAUDE.md
    ~/.claude/hooks/veteran_write_guard.py

`~/.claude` is not a git repo, so those live files have no undo and no backup.
This folder exists only so a machine loss does not take them with it.

**Edit the live file, then re-copy here.** If you edit this copy instead, the two
drift and the backup becomes a lie - the exact failure the ledger records for
stale handoffs and duplicated docs.

Refresh with:

    cp ~/.claude/settings.json ~/.claude/CLAUDE.md ~/.claude/skills/tools/config-backup/
    cp ~/.claude/hooks/veteran_write_guard.py ~/.claude/skills/tools/config-backup/
