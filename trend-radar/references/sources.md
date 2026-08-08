# Source map

Where to look during the qualitative sweep (Phase 3). Pick 3-5 sources that
match the lanes in scope. Sweeping everything produces a slow, bloated digest.

This runs on a normal Windows machine with unrestricted internet and an
authenticated `gh` CLI - not a sandbox. `curl`, `gh api` and `python` can all
reach the open web directly, which is usually faster and cheaper than
`WebFetch` for anything that returns JSON. Use `WebSearch`/`WebFetch` for HTML
pages and for discovery questions.

## Contents
1. Reachable directly (gh / curl / python)
2. Anthropic first-party
3. Claude / Agent Skills
4. Claude Code plugins and marketplaces
5. MCP
6. General GitHub trending
7. Discussion and launch signal
8. Package-ecosystem signal
9. Search phrasings that work

---

## 1. Reachable directly (gh / curl / python)

**GitHub API via `gh`** - `gh api "search/repositories?q=..."`
Authenticated, so 30 searches/min and 5,000 core calls/hr. This is the engine
behind `scripts/gh_trends.py`. Useful qualifiers beyond what the script uses:
- `topic:X` - most reliable filter; better precision than free text
- `org:X` - the whole of a first-party org in one call
- `in:name,description` - avoids matching the entire README
- `created:>YYYY-MM-DD` / `pushed:>YYYY-MM-DD`
- `stars:>N`, `forks:>N`, `language:X`, `archived:false`
- `sort=stars|forks|updated`

**Releases** - `gh api repos/<owner>/<repo>/releases`
The single best "did I miss something?" endpoint, and invisible to any
star-based scan. Covered by `--mode releases`.

**Raw file check** - `https://raw.githubusercontent.com/<owner>/<repo>/main/<path>`
Read a `SKILL.md`, `plugin.json`, `package.json`, or install script directly
during vetting without cloning anything.

**Registry metadata** - `https://registry.npmjs.org/<pkg>` and
`https://pypi.org/pypi/<pkg>/json` give release cadence, maintainer count and
publish dates. A sparse release history on a repo claiming production
readiness is a signal worth reporting.

---

## 2. Anthropic first-party

Highest signal-to-noise in the whole map. A change here affects tools the user
already runs every day, so check it before anything community-built.

- `github.com/anthropics/claude-code` - **releases are the changelog.** New
  features, breaking changes, and settings land here first.
- `github.com/anthropics/skills` - official skills.
- `github.com/anthropics/claude-plugins-official` - Anthropic-managed plugin
  directory. Check here before recommending a community plugin that may now
  be redundant.
- `github.com/anthropics/claude-agent-sdk-python` (and the TypeScript SDK) -
  release notes flag breaking changes ahead of the CLI.
- `docs.claude.com` and Anthropic's news/engineering posts - model launches,
  deprecations, pricing. `WebFetch` these.

`org:anthropics pushed:>DATE` in one search call covers the repo side.

---

## 3. Claude / Agent Skills

- `github.com/anthropics/skills` - the authoritative baseline.
- `github.com/ComposioHQ/awesome-claude-skills` - broadest community curation.
- `github.com/travisvn/awesome-claude-skills` - Claude Code focused.
- `github.com/obra/superpowers` - large battle-tested skill library.
- GitHub search: `topic:claude-skills`, `topic:agent-skills`,
  `topic:claude-code`, `"SKILL.md" in:readme created:>DATE`.

Caveat: curated awesome-lists lag by weeks and rarely remove dead entries.
Use them for breadth, the API for recency, and always confirm a repo is still
active before recommending it.

---

## 4. Claude Code plugins and marketplaces

A plugin bundles skills, MCP servers, hooks and slash commands together, so
one good marketplace is worth more than ten loose repos - and one bad one is a
correspondingly larger blast radius.

- `github.com/anthropics/claude-plugins-official` - start here.
- GitHub search: `topic:claude-code-plugin`, `topic:claude-plugin`,
  `claude code marketplace in:name,description`.
- A marketplace repo carries `.claude-plugin/marketplace.json`; a plugin
  carries `plugin.json`. Fetch either raw to see what it actually ships
  before recommending it.

Installing a marketplace is a standing trust decision, not a one-off: it can
serve updated code later. Weigh it accordingly in Phase 5.

---

## 5. MCP

- `https://registry.modelcontextprotocol.io/v0/servers?limit=30` - the
  official registry. Supports `?search=<term>` and `?updated_since=`, which
  makes it the best "what changed this week" source in this lane. Plain JSON,
  so `curl` or `python` beats `WebFetch`.
- `github.com/modelcontextprotocol/servers` - reference implementations.
- `github.com/modelcontextprotocol/registry` - registry source and API docs.
- Third-party directories (Smithery, Glama, PulseMCP) - wider coverage, looser
  curation. Treat listings as leads, not endorsements.
- GitHub search: `topic:mcp-server`, `topic:model-context-protocol`.

Registries list self-reported metadata. A listing is not a review and not a
security audit.

---

## 6. General GitHub trending

- `github.com/trending` - HTML only, no API, opaque ranking. `WebFetch` it as
  a cross-check, not as the source of truth. `?since=daily|weekly|monthly`
  and `/<language>` work.
- The script's stars-per-day metric is more defensible and reproducible;
  prefer it when the two disagree, and say so.

---

## 7. Discussion and launch signal

Stars measure attention. Discussion measures whether practitioners think
something is real - and that is where the "why now" line in the report comes
from.

- Hacker News via Algolia - covered by `--mode hn`. Direct URL:
  `https://hn.algolia.com/api/v1/search?tags=story&query=<term>`
  Add `&restrictSearchableAttributes=title&typoTolerance=false&advancedSyntax=true`
  or the results are badly polluted: Algolia ORs bare words, searches URLs and
  author names, and its typo tolerance matches `mcp` against `map`.
  Read the comments, not just the headline - HN is where you find out the
  benchmark was cherry-picked.
- `r/LocalLLaMA`, `r/ClaudeAI` - practitioner reports and failure stories.
- Maintainer release notes - the primary source for "what actually changed,"
  and immune to the hype cycle.

---

## 8. Package-ecosystem signal

A repo with real adoption usually has published packages with a steady release
cadence. Weekly npm downloads or PyPI release history separate a tool people
run from a tool people star. Check this when a repo's star count feels
disproportionate to its substance.

---

## 9. Search phrasings that work

Discovery beats lookup. Lookups return the same canonical pages every time,
which is what makes a digest feel stale.

Good: `new MCP servers <month> <year>`, `Claude Code plugins released this week`,
`open source <domain> tool launched <month>`, `<tool> vs <tool> real world`
Weak: `best MCP servers`, `top GitHub repos`, `awesome AI tools`

Always include the current month and year - the model's own sense of "recent"
is anchored to its training cutoff, and undated queries surface last year's
roundups with confident-sounding freshness.
