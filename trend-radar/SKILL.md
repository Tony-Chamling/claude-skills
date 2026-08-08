---
name: trend-radar
description: Scan for what is genuinely new and trending in the developer and AI-tooling world - trending GitHub repos, new Claude/Agent Skills, new Claude Code plugins and marketplaces, new MCP servers, breakout open-source projects - AND new releases of tools the user already runs, then rank them by real momentum, vet them for safety, and report only what is worth the user's time. Use this skill whenever the user asks what is trending, what is new, what is hot, what they are missing out on, what to install, what cool repos or skills or plugins came out recently, whether their tools have updates, asks for a weekly or monthly digest of the ecosystem, mentions GitHub trending, awesome lists, MCP servers, Claude skills or plugin discovery, or says anything like "anything cool lately", "what should I be using", "am I missing anything", "what's new in Claude Code", or "find me tools for X". Trigger it even when the request is vague or casual - discovery questions are exactly what this is for.
---

# Trend Radar

Find what is actually new and worth adopting - and filter out the 90% that is
hype, abandoned, already installed, or a security liability.

Two failure modes this skill exists to prevent. The first is handing back a
list of famous repos the user already knows about. The second is subtler and
more common: treating "new" as the only axis. Most of what a working
developer misses is not a new repo at all - it is a new *version* of something
already installed, quietly shipping a feature or a breaking change. The
scanner covers both.

---

## Phase 0 - Know what the user already has

Run this first. It takes two seconds and it is what stops the digest from
recommending something installed two months ago.

```powershell
python scripts/inventory.py
```

It writes `state/inventory.json` - the names of installed skills, plugins,
marketplaces and MCP servers. The scanner reads it and flags any candidate
that matches with `ALREADY-INSTALLED`. It reads names only, never settings
values, because those files hold live credentials.

---

## Phase 1 - Set the scope

Infer from the request; ask at most one question, and only if genuinely
ambiguous.

**Lanes:**

| Lane | Covers |
|---|---|
| `anthropic` | First-party only: `org:anthropics`, `org:modelcontextprotocol` |
| `skills` | Claude / Agent Skills, skill marketplaces |
| `plugins` | Claude Code plugins and plugin marketplaces |
| `mcp` | MCP servers, clients, registries, gateways |
| `agents` | Agent frameworks, coding agents, orchestration harnesses |
| `breakout` | Category-agnostic - whatever broke out recently, any domain |
| `ops` | Document extraction/OCR, RAG, spreadsheet and back-office automation, self-hosted business tooling |

Default for an open-ended "what's trending?" → `anthropic skills plugins mcp breakout`.
Default for "anything useful for my work?" → `ops skills mcp`.
Default for "am I missing anything / what's new in Claude Code?" → start with
`--mode releases`, then the `anthropic` lane.

The `anthropic` lane is deliberately first-party only. Its value is "the
people who build the thing shipped something," and mixing community repos into
it destroys exactly that signal - so those live in `skills` and `plugins`.

**Time window.** Default: created within 120 days, active within 30. For a
recurring digest, narrow to the period since the last one.

**Repeat suppression.** `state/seen.json` records what previous digests
reported. The scanner flags repeats as `seen-<date>`; skip them unless their
status materially changed. Re-reporting the same repo weekly is the fastest
way to make a digest worthless. Update the file in Phase 6.

---

## Phase 2 - Quantitative sweep

The scanner is the backbone of the report - it produces numbers, not vibes.
It has three modes, and "what am I missing?" usually needs more than one.

**New repos** (discovery):

```powershell
python scripts/gh_trends.py --lanes anthropic skills plugins mcp --top 8
```

**New releases of tools already in use** (the axis pure discovery cannot see):

```powershell
python scripts/gh_trends.py --mode releases --window 30
```

Watch list lives in `state/watch.txt`, one `owner/repo` per line; without it
the script uses a sensible default set. Add the repos behind the user's own
tools as you learn them - that list is what makes this mode valuable.

**Discussion signal** (what practitioners actually think):

```powershell
python scripts/gh_trends.py --mode hn --window 30 --hn-points 150
```

Useful flags: `--lanes all`, `--window 14` (tighter recency),
`--min-stars 200` (higher bar), `--max-queries 8` (to stay well inside limits).

**How ranking works.** Momentum = **stars per day since creation**, which
separates a repo that gained 3,000 stars this week from one that gained 3,000
over three years. Repos older than 365 days are labelled `established` and
ranked below breakouts, because velocity-since-creation understates a mature
project's recent surge - if one matters, confirm its recent traction with
`WebSearch` rather than trusting the number.

**Auth.** The script uses the `gh` CLI when it is installed and logged in,
which raises GitHub search from 10 requests/min to 30 and general API calls
from 60/hr to 5,000/hr. Nothing secret passes through the conversation. If
`gh` is absent it falls back to `GITHUB_TOKEN`, then to anonymous with longer
sleeps. Rate-limited queries are listed under "Incomplete queries" - cover
those lanes with `WebSearch` rather than silently dropping them.

---

## Phase 3 - Qualitative sweep

The API cannot see a skill inside a monorepo, a launch discussed on Hacker
News, a registry listing, or a deprecation notice. Cover the gap with
`WebSearch` and `WebFetch`.

Read `references/sources.md` for the source map. Pick 3-5 sources matching the
lanes in scope; do not sweep all of them.

Run at least one search shaped as a **discovery** question rather than a
lookup - "new MCP servers August 2026", "Claude Code plugins released this
month" - because lookups return the same canonical results every time and
produce a stale-feeling digest. Always include the current month and year:
the model's own sense of "recent" is anchored to its training cutoff.

---

## Phase 4 - Filter hard

Cut before ranking. Most candidates should die here.

**Cut outright:**
- Archived, or no commits in 60+ days (the script flags both).
- Already installed, unless a release materially changed it.
- Star count with no substance - a README, a link list, or a wrapper with no
  implementation. Check the file tree, not the star count.
- A rename or fork of something already well known, with no meaningful delta.
- Anything reported in a previous digest (`seen-` flag).

**Keep but flag:**
- `no-license` - legally unusable at work, regardless of quality.
- `very-new-verify` - under two weeks old with thousands of stars. Sometimes a
  genuine viral launch, sometimes purchased. Say which you think it is.
- `odd-fork-ratio` - very high stars relative to forks. Real tools get forked.
- Single-maintainer projects with no tests and no releases.

**The relevance test.** For each survivor, answer in one sentence: *what could
the user do next week that they cannot do today?* If there is no answer, cut
it. Novelty alone does not earn a slot.

---

## Phase 5 - Vet anything installable

Before recommending the user install a skill, plugin, or MCP server, work
through `references/vetting.md`. This is not a formality.

A Claude Skill, a Claude Code plugin, and an MCP server all execute code
inside the user's environment with access to their files and connected
accounts. A malicious or careless one is a supply-chain compromise, and star
count is not evidence of safety - a repo can be popular and still exfiltrate
credentials.

State a trust verdict for every installable item: **Safe to try / Read the
source first / Do not install.** No verdict, no recommendation.

---

## Phase 6 - Report

Use this structure. Adapt the wording, keep the shape.

```markdown
# Trend Radar - <date> (<period covered>)

## Update what you have
Releases since the last digest for tools already installed. Lead with this
when anything here is a breaking change or a feature the user asked for
before - it is worth more than any new repo.
- **<tool> <version>** - <what changed that matters to them>. <upgrade command>

## The three that matter
1. **<name>** - <what it does in one line>
   Why now: <what changed / why it broke out>
   For you: <the concrete thing it unlocks for this user>
   Trust: <verdict> | <stars, velocity, age, license>
   <install command or link>
(repeat for 2 and 3)

## Also worth a look
- **<name>** - <one line>. <one-line reason>. <link>

## Watchlist
Too early or unproven to adopt, but worth revisiting.
- **<name>** - <what would have to be true for this to matter>

## Skipped, and why
Two or three things that look like they should be here but are not -
abandoned, unlicensed, all hype, already installed.

## Try this week
One concrete action, with the exact command to run.
```

**Rules for the report:**
- **Three headline items, maximum.** A list of twenty is a list of zero.
- Numbers get cited: stars, velocity, age, license. Claims get sourced.
- "For you" must be specific to this user's actual work. Interesting but
  irrelevant belongs in "Also worth a look," not the headline.
- Include **Skipped** every time. A digest that only ever says "this is
  great" trains the user to ignore it.
- If a scan genuinely turns up nothing good, say so. A short honest digest
  beats a padded one.

**Then record what was reported**, so the next run does not repeat it:

```powershell
python scripts/gh_trends.py --record owner/repo1 owner/repo2
```

---

## Delivery

Keep short digests inline in chat. Write a file only if the user wants to keep
or share it - save Markdown next to the skill in `state/digests/` and tell
them the path.

If the user wants this on a schedule, mention it can run as a recurring task
rather than something they have to remember to ask for.

---

## Reference files

- `references/sources.md` - where to look, per lane, with real endpoints.
  Read during Phase 3.
- `references/vetting.md` - the trust rubric and red flags.
  Read during Phase 5, before recommending any install.
