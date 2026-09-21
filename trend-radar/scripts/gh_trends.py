#!/usr/bin/env python3
"""
gh_trends.py - Quantitative scanner for the trend-radar skill.

Three things "missing out" can mean, so this covers all three:
  1. NEW repos breaking out            -> --mode repos   (default)
  2. NEW versions of what you already run -> --mode releases
  3. What practitioners are ARGUING about -> --mode hn

Auth: prefers the `gh` CLI, which is already logged in on this machine.
That raises GitHub search from 10 req/min (anonymous) to 30, and general
API calls from 60/hr to 5000/hr - and the token never passes through the
model or the chat. Falls back to GITHUB_TOKEN, then to anonymous.

Usage (PowerShell or bash, from the skill directory):
    python scripts/gh_trends.py --lanes anthropic skills mcp
    python scripts/gh_trends.py --lanes all --window 14
    python scripts/gh_trends.py --mode releases
    python scripts/gh_trends.py --mode hn --hn-terms "claude code" mcp
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

NOW = datetime.now(timezone.utc)
SKILL_DIR = Path(__file__).resolve().parent.parent
STATE_DIR = SKILL_DIR / "state"

# ---------------------------------------------------------------- lanes

# {w} = recent-activity date, {w2} = creation date, {min} = min stars.
# Queries are deliberately narrow: broad full-text search returns tens of
# thousands of irrelevant repos and burns the rate limit on noise.
LANES = {
    # First-party Anthropic. Highest signal-to-noise lane by a wide margin -
    # a change here affects every tool the user already runs, so it is
    # scanned first and reported even when the numbers are unremarkable.
    "anthropic": [
        # Strictly first-party. Keep community repos out of this lane even
        # when they match on topic - the whole value here is "the people who
        # make the thing shipped something", which a mixed lane destroys.
        "org:anthropics pushed:>{w}",
        "org:modelcontextprotocol pushed:>{w}",
    ],
    "skills": [
        "topic:claude-skills pushed:>{w}",
        "topic:agent-skills pushed:>{w}",
        "topic:claude-code pushed:>{w} stars:>{min}",
        "claude skill in:name,description created:>{w2} stars:>{min}",
    ],
    # Plugins/marketplaces are a distribution channel of their own now -
    # a plugin bundles skills, MCP servers, hooks and commands together,
    # so one good marketplace is worth more than ten loose repos.
    "plugins": [
        "topic:claude-code-plugin pushed:>{w}",
        "topic:claude-plugin pushed:>{w}",
        "claude code marketplace in:name,description pushed:>{w} stars:>{min}",
    ],
    "mcp": [
        "topic:mcp-server created:>{w2} stars:>{min}",
        "topic:model-context-protocol pushed:>{w} stars:>{min}",
        "mcp server in:name,description created:>{w2} stars:>{min}",
    ],
    "agents": [
        "topic:ai-agents created:>{w2} stars:>{min}",
        "topic:agentic-ai pushed:>{w} stars:>{min}",
        "coding agent in:name,description created:>{w2} stars:>{min}",
    ],
    "breakout": [
        # Category-agnostic: whatever broke out recently, any domain.
        "created:>{w2} stars:>800",
        "created:>{w} stars:>300",
    ],
    "ops": [
        # Back-office / document automation / self-hosted business tooling.
        "invoice OR receipt OR ocr in:name,description created:>{w2} stars:>{min}",
        "topic:rag created:>{w2} stars:>{min}",
        "topic:self-hosted pushed:>{w} stars:>{min}",
        "google apps script in:name,description pushed:>{w} stars:>{min}",
    ],
}

# Repos worth watching for RELEASES rather than discovery - the tools the
# user's own apps and skills already depend on. Missing a breaking change
# here costs more than missing a shiny new repo.
DEFAULT_WATCH = [
    "anthropics/claude-code",
    "anthropics/skills",
    "anthropics/claude-agent-sdk-python",
    "modelcontextprotocol/servers",
    "modelcontextprotocol/registry",
    "obra/superpowers",
    "jsvine/pdfplumber",
    "RapidAI/RapidOCR",
    "google/model-viewer",
    "pmndrs/react-three-fiber",
]

# ---------------------------------------------------------------- transport

USE_GH = False


def detect_auth():
    """Prefer the gh CLI. It is already authenticated, so the user never has
    to create or paste a token, and nothing secret enters the conversation."""
    global USE_GH
    if shutil.which("gh"):
        try:
            r = subprocess.run(["gh", "auth", "status"], capture_output=True,
                               encoding="utf-8", errors="replace", timeout=20)
            if r.returncode == 0:
                USE_GH = True
                return "gh CLI (authenticated) - 30 searches/min, 5000 core/hr"
        except Exception:
            pass
    if os.environ.get("GITHUB_TOKEN"):
        return "GITHUB_TOKEN - 30 searches/min"
    return "anonymous - 10 searches/min, expect rate limiting"


def api_get(path, retries=3):
    """GET an api.github.com path. Returns (data, error)."""
    for attempt in range(retries):
        if USE_GH:
            try:
                # encoding must be explicit: text=True decodes with the
                # Windows default (cp1252), and a single emoji in a repo
                # description then kills the reader thread and silently
                # returns stdout=None - which looks like an API failure and
                # drops a whole lane at random.
                r = subprocess.run(
                    ["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                    capture_output=True, encoding="utf-8", errors="replace",
                    timeout=90)
                if r.returncode == 0:
                    return json.loads(r.stdout), None
                err = (r.stderr or "").strip()
                if "rate limit" in err.lower() or "was submitted too quickly" in err.lower():
                    wait = 20 * (attempt + 1)
                    print(f"  rate limited, waiting {wait}s...", file=sys.stderr)
                    time.sleep(wait)
                    continue
                return None, err[:180] or f"gh exit {r.returncode}"
            except Exception as e:
                return None, str(e)[:180]
        else:
            url = f"https://api.github.com/{path}"
            headers = {"Accept": "application/vnd.github+json",
                       "User-Agent": "trend-radar-skill"}
            tok = os.environ.get("GITHUB_TOKEN")
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=45) as resp:
                    return json.loads(resp.read().decode()), None
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    wait = int(e.headers.get("retry-after") or 20 * (attempt + 1))
                    print(f"  rate limited, waiting {wait}s...", file=sys.stderr)
                    time.sleep(wait)
                    continue
                return None, f"HTTP {e.code}"
            except Exception as e:
                return None, str(e)[:180]
    return None, "rate limited after retries"


# ---------------------------------------------------------------- scoring

def load_inventory():
    """What the user already has. A digest that recommends an installed tool
    is noise, so candidates get flagged rather than silently ranked."""
    f = STATE_DIR / "inventory.json"
    if f.exists():
        try:
            return set(json.loads(f.read_text(encoding="utf-8")).get("tokens", []))
        except Exception:
            return set()
    return set()


def load_seen():
    """Repos reported in previous digests, so a weekly run does not serve the
    same three repos every week - the fastest way to make a digest ignored."""
    f = STATE_DIR / "seen.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def score(repo, inventory, seen):
    created = datetime.fromisoformat(repo["created_at"].replace("Z", "+00:00"))
    pushed = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
    age_days = max((NOW - created).days, 1)
    idle_days = (NOW - pushed).days
    stars = repo["stargazers_count"]
    forks = repo.get("forks_count", 0)
    full = repo["full_name"]
    short = full.split("/")[-1].lower()

    velocity = stars / age_days
    established = age_days > 365

    flags = []
    if repo.get("archived"):
        flags.append("ARCHIVED")
    if idle_days > 60:
        flags.append(f"stale-{idle_days}d")
    if not repo.get("license"):
        flags.append("no-license")
    if stars > 2000 and forks and stars / forks > 400:
        flags.append("odd-fork-ratio")
    if age_days < 14 and stars > 3000:
        flags.append("very-new-verify")
    if not (repo.get("description") or "").strip():
        flags.append("no-description")
    if short in inventory or full.lower() in inventory:
        flags.append("ALREADY-INSTALLED")
    if full in seen:
        flags.append(f"seen-{seen[full]}")

    return {
        "name": full,
        "url": repo["html_url"],
        "desc": (repo.get("description") or "").strip()[:180],
        "stars": stars,
        "forks": forks,
        "lang": repo.get("language") or "-",
        "age_days": age_days,
        "idle_days": idle_days,
        "velocity": round(velocity, 1),
        "established": established,
        "topics": repo.get("topics", [])[:6],
        "license": (repo.get("license") or {}).get("spdx_id") or "none",
        "flags": flags,
    }


# ---------------------------------------------------------------- modes

def mode_repos(a):
    lanes = list(LANES) if "all" in a.lanes else [l for l in a.lanes if l in LANES]
    if not lanes:
        sys.exit(f"No valid lanes. Choose from: {' '.join(LANES)} | all")

    w = (NOW - timedelta(days=a.window)).strftime("%Y-%m-%d")
    w2 = (NOW - timedelta(days=a.wide_window)).strftime("%Y-%m-%d")
    inventory, seen = load_inventory(), load_seen()
    budget = a.max_queries
    global_seen = set()          # cross-lane dedupe
    result, errors, md = {}, [], []

    md.append(f"# GitHub trend scan - {NOW.strftime('%Y-%m-%d %H:%M UTC')}")
    md.append(f"Activity since {w} | created since {w2} | min stars {a.min_stars}")
    md.append(f"Auth: {AUTH_DESC}\n")

    for lane in lanes:
        rows = []
        for tmpl in LANES[lane]:
            if budget <= 0:
                errors.append("query budget exhausted - remaining queries skipped")
                break
            q = tmpl.format(w=w, w2=w2, min=a.min_stars)
            budget -= 1
            print(f"[{lane}] {q}", file=sys.stderr)
            path = ("search/repositories?q=" + urllib.parse.quote(q) +
                    f"&sort=stars&order=desc&per_page={a.per_page}")
            data, err = api_get(path)
            if err:
                errors.append(f"{q} -> {err}")
                continue
            for r in data.get("items", []):
                if r["full_name"] in global_seen:
                    continue
                global_seen.add(r["full_name"])
                rows.append(score(r, inventory, seen))
            time.sleep(a.sleep)
        rows.sort(key=lambda x: (not x["established"], x["velocity"]), reverse=True)
        result[lane] = rows
        md.append(md_table(lane, rows, a.top))

    if errors:
        md.append("### Incomplete queries\n")
        md += [f"- {e}" for e in errors]
        md.append("\nCover these lanes with WebSearch instead of dropping them.\n")

    write_json(a.json_out, {"mode": "repos", "generated": NOW.isoformat(),
                            "lanes": result, "errors": errors})
    print("\n".join(md))


def md_table(lane, rows, top):
    lines = [f"### Lane: {lane}", "",
             "| Repo | Stars | Velocity | Age | Lang | Flags |",
             "|---|---:|---:|---:|---|---|"]
    if not rows:
        lines.append("| _no results_ | | | | | |")
    for r in rows[:top]:
        vel = "n/a (established)" if r["established"] else f"{r['velocity']}/day"
        lines.append(
            f"| [{r['name']}]({r['url']}) | {r['stars']:,} | {vel} | "
            f"{r['age_days']}d | {r['lang']} | {', '.join(r['flags']) or '-'} |")
        lines.append(f"| | | {r['desc']} | | | |")
    return "\n".join(lines) + "\n"


def mode_releases(a):
    """New versions of tools already in use. Discovery scans cannot see this:
    a repo that shipped a breaking change this week looks identical to one
    that shipped nothing, if you only look at stars."""
    watch = list(DEFAULT_WATCH)
    wf = STATE_DIR / "watch.txt"
    if wf.exists():
        watch = [l.strip() for l in wf.read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]

    cutoff = NOW - timedelta(days=a.window)
    out, errors = [], []
    md = [f"# Releases since {cutoff.strftime('%Y-%m-%d')} "
          f"({len(watch)} watched repos)\n",
          "| Repo | Release | Published | Notes |", "|---|---|---|---|"]

    for repo in watch:
        # per_page was 5: claude-code ships near-daily, so 5 releases filled the
        # window and silently hid 2.1.265 on 2026-09-13. Fetch more, and say so
        # when even this many might not reach the start of the window.
        data, err = api_get(f"repos/{repo}/releases?per_page=20")
        if err:
            errors.append(f"{repo} -> {err}")
            continue
        in_window = 0
        for rel in data or []:
            pub = rel.get("published_at")
            if not pub:
                continue
            when = datetime.fromisoformat(pub.replace("Z", "+00:00"))
            if when < cutoff:
                continue
            in_window += 1
            body = (rel.get("body") or "").replace("\n", " ").replace("|", "/")
            rec = {"repo": repo, "tag": rel.get("tag_name"),
                   "name": rel.get("name"), "published": pub,
                   "url": rel.get("html_url"),
                   "prerelease": rel.get("prerelease", False),
                   "body": body[:400]}
            out.append(rec)
            md.append(f"| {repo} | [{rec['tag']}]({rec['url']}) | "
                      f"{pub[:10]} | {body[:110]} |")
        if data and in_window == len(data):
            errors.append(f"{repo} -> all {len(data)} fetched releases fall inside the "
                          "window; older ones in the window may be missing")

    if len(md) == 4:
        md.append("| _nothing new in the window_ | | | |")
    if errors:
        md.append("\n### Could not check\n")
        md += [f"- {e}" for e in errors]

    write_json(a.json_out, {"mode": "releases", "generated": NOW.isoformat(),
                            "releases": out, "errors": errors})
    print("\n".join(md))


def mode_hn(a):
    """Discussion signal. Stars measure attention; comments measure whether
    practitioners think a thing is real - which is where the 'why now' line
    in the report comes from, and where cherry-picked benchmarks get caught."""
    since = int((NOW - timedelta(days=a.window)).timestamp())
    out, seen_ids = [], set()
    rows = []
    for term in a.hn_terms:
        # Algolia ORs bare words, so "claude code" would match any story
        # about code. Quoting + advancedSyntax forces a phrase match, which
        # is the difference between a signal list and a news dump.
        # ...and it searches url/author/body too, so a story can match on a
        # domain name alone. Restricting to the title is the right
        # precision/recall trade for a digest: a launch worth knowing about
        # says so in its headline.
        phrase = f'"{term}"' if " " in term else term
        url = ("https://hn.algolia.com/api/v1/search?tags=story"
               f"&query={urllib.parse.quote(phrase)}&advancedSyntax=true"
               "&restrictSearchableAttributes=title&typoTolerance=false"
               f"&numericFilters=created_at_i>{since},points>{a.hn_points}"
               "&hitsPerPage=15")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "trend-radar-skill"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                hits = json.loads(resp.read().decode()).get("hits", [])
        except Exception as e:
            rows.append(f"| - | - | _query '{term}' failed: {str(e)[:60]}_ | - |")
            continue
        for h in hits:
            oid = h.get("objectID")
            if oid in seen_ids:      # one story often matches several terms
                continue
            seen_ids.add(oid)
            out.append({"term": term, "title": h.get("title"),
                        "points": h.get("points", 0),
                        "comments": h.get("num_comments", 0),
                        "url": h.get("url"),
                        "hn": f"https://news.ycombinator.com/item?id={oid}",
                        "date": (h.get("created_at") or "")[:10]})
        time.sleep(1)

    out.sort(key=lambda x: x["points"], reverse=True)
    md = [f"# Hacker News - last {a.window} days (min {a.hn_points} points)\n",
          "| Points | Comments | Title | Date |", "|---:|---:|---|---|"]
    for r in out:
        md.append(f"| {r['points']} | [{r['comments']}]({r['hn']}) | "
                  f"{r['title']} | {r['date']} |")
    md += rows
    if not out:
        md.append("| - | - | _no stories over the threshold_ | - |")
    write_json(a.json_out, {"mode": "hn", "generated": NOW.isoformat(), "stories": out})
    print("\n".join(md))


def write_json(path, payload):
    p = Path(path) if path else STATE_DIR / "last_scan.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"\n_JSON: {p}_", file=sys.stderr)


# ---------------------------------------------------------------- cli

def main():
    global AUTH_DESC
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["repos", "releases", "hn"], default="repos")
    p.add_argument("--lanes", nargs="+", default=["anthropic", "skills", "mcp", "breakout"],
                   help=f"any of: {' '.join(LANES)} | all")
    p.add_argument("--window", type=int, default=30,
                   help="recent-activity window in days (also the releases/HN window)")
    p.add_argument("--wide-window", type=int, default=120,
                   help="creation window in days for 'new repo' lanes")
    p.add_argument("--min-stars", type=int, default=60)
    p.add_argument("--per-page", type=int, default=15)
    p.add_argument("--top", type=int, default=8, help="rows shown per lane")
    p.add_argument("--sleep", type=float, default=2.5,
                   help="seconds between searches; 2.5 fits the authenticated 30/min")
    p.add_argument("--max-queries", type=int, default=20)
    p.add_argument("--hn-terms", nargs="+",
                   default=["claude code", "mcp", "ai agents", "agent skills"])
    p.add_argument("--hn-points", type=int, default=100)
    p.add_argument("--json-out", default="")
    p.add_argument("--record", nargs="+", metavar="OWNER/REPO",
                   help="mark repos as reported so future digests skip them")
    a = p.parse_args()

    # Repo descriptions are full of emoji; a cp1252 console would raise
    # UnicodeEncodeError on output after the scan already succeeded.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    AUTH_DESC = detect_auth()
    print(f"auth: {AUTH_DESC}", file=sys.stderr)
    if not USE_GH and a.sleep < 6:
        a.sleep = 7.0     # anonymous is 10/min; do not hammer it
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if a.record:
        seen = load_seen()
        today = NOW.strftime("%Y-%m-%d")
        for repo in a.record:
            seen[repo] = today
        f = STATE_DIR / "seen.json"
        f.write_text(json.dumps(seen, indent=1, sort_keys=True), encoding="utf-8")
        print(f"recorded {len(a.record)} repo(s) as reported on {today} -> {f}")
        return

    {"repos": mode_repos, "releases": mode_releases, "hn": mode_hn}[a.mode](a)


if __name__ == "__main__":
    main()
