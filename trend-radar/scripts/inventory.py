#!/usr/bin/env python3
"""
inventory.py - What is already installed on this machine.

A trend digest that recommends something the user installed two months ago
is worse than no digest: it burns their attention and teaches them the
report is not paying attention. This builds the exclusion list that
gh_trends.py uses to flag candidates as ALREADY-INSTALLED.

It only reads names - skill folders, plugin names, MCP server keys. It never
reads settings values, tokens, or the contents of .claude.json beyond the
mcpServers keys, because those files hold live credentials.

Usage:
    python scripts/inventory.py          # write state/inventory.json
    python scripts/inventory.py --print  # also show what it found
"""

import argparse
import json
from pathlib import Path

HOME = Path.home()
SKILL_DIR = Path(__file__).resolve().parent.parent
STATE_DIR = SKILL_DIR / "state"

SKILL_DIRS = [
    HOME / ".claude" / "skills",
    HOME / ".agents" / "skills",
    HOME / ".claude" / "plugins" / "marketplaces",
]
IGNORE = {"_backups", "node_modules", ".git", "__pycache__", "cache", "data"}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def collect():
    skills, plugins, mcp, marketplaces = set(), set(), set(), set()

    for d in SKILL_DIRS:
        if not d.is_dir():
            continue
        for child in d.iterdir():
            if not child.is_dir() or child.name in IGNORE or child.name.startswith("."):
                continue
            if "marketplaces" in str(d):
                marketplaces.add(child.name)
            # A folder is a skill only if it holds a SKILL.md - loose folders
            # like docs/ or tools/ would otherwise hide real candidates.
            elif (child / "SKILL.md").is_file():
                skills.add(child.name)

    # Schema: {"version": 2, "plugins": {"<name>@<marketplace>": [ ... ]}}
    # Read the nested "plugins" map; the top level also holds a schema
    # version number that is not a plugin name.
    data = read_json(HOME / ".claude" / "plugins" / "installed_plugins.json")
    if isinstance(data, dict):
        entries = data.get("plugins") if isinstance(data.get("plugins"), dict) else data
        for name in entries:
            if name in ("version", "plugins"):
                continue
            plugins.add(str(name))
            if "@" in str(name):
                base, market = str(name).split("@", 1)
                plugins.add(base)
                marketplaces.add(market)

    km = read_json(HOME / ".claude" / "plugins" / "known_marketplaces.json")
    if isinstance(km, dict):
        marketplaces.update(km.keys())

    # MCP server names only - never the config values, which hold secrets.
    for cfg in [HOME / ".claude.json", HOME / ".claude" / "settings.json"]:
        data = read_json(cfg)
        if not isinstance(data, dict):
            continue
        for key in ("mcpServers", "mcp_servers"):
            if isinstance(data.get(key), dict):
                mcp.update(data[key].keys())
        projects = data.get("projects")
        if isinstance(projects, dict):
            for proj in projects.values():
                if isinstance(proj, dict) and isinstance(proj.get("mcpServers"), dict):
                    mcp.update(proj["mcpServers"].keys())

    return skills, plugins, mcp, marketplaces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", dest="show", action="store_true")
    a = ap.parse_args()

    skills, plugins, mcp, marketplaces = collect()

    # Flat lowercase match set. Hyphen/underscore variants are included
    # because the same tool is routinely named three ways across ecosystems.
    tokens = set()
    for name in list(skills) + list(plugins) + list(mcp) + list(marketplaces):
        n = str(name).lower()
        tokens.update({n, n.replace("_", "-"), n.replace("-", "_"),
                       n.replace("-", ""), n.split(":")[-1]})

    payload = {
        "skills": sorted(skills),
        "plugins": sorted(plugins),
        "mcp_servers": sorted(mcp),
        "marketplaces": sorted(marketplaces),
        "tokens": sorted(t for t in tokens if len(t) > 2),
    }
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    out = STATE_DIR / "inventory.json"
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")

    print(f"skills:       {len(skills)}")
    print(f"plugins:      {len(plugins)}")
    print(f"mcp servers:  {len(mcp)}")
    print(f"marketplaces: {len(marketplaces)}")
    print(f"-> {out}")
    if a.show:
        for label, vals in (("SKILLS", skills), ("PLUGINS", plugins),
                            ("MCP", mcp), ("MARKETPLACES", marketplaces)):
            print(f"\n{label}: {', '.join(sorted(vals)) or '-'}")


if __name__ == "__main__":
    main()
