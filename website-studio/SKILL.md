---
name: website-studio
description: Copy a website design from a screenshot or URL; design or redesign a site's look; rebrand or adapt a website template; edit text/images/prices/sections on an existing static site; preview or publish/deploy a static site; pixel-match a build to a reference; check a site's quality/accessibility/SEO before it goes live. Use for landing pages, portfolios, brochure sites, single-file HTML sites, hero sections, or when the user mentions Netlify, GitHub Pages, or "make my site look professional". Windows, non-technical owner. Not for apps with logins/databases — use app-forge for those.
---

# Website Studio

One skill, seven numbered stages. Load ONLY the stage(s) the job needs —
never all seven. Read `CORE.md` once at the start of any job; it always wins.

## Not this skill

| The job | Use instead |
|---|---|
| An app with logins, a database, or saved user data | `app-forge` |
| A 3D model, product spinner, or AR button on the page | `web3d-studio` |
| Picking a visual direction from scratch, with no reference to copy | `frontend-design` |

## Route the job

| The user wants to… | Load stage(s) |
|---|---|
| Copy a design from a screenshot or URL | 1 → 2 → 3 → 4 |
| Design a new site from scratch | 1 → 2 → 3 → 4 |
| Rebrand an existing template | 1 → 5 → (6) |
| Change text / photos / prices on a site | 6 only |
| Preview or publish a site | 7 |

Stage files live in `stages/` (`1-brief.md` … `7-publish.md`). With each
stage, also load its lessons file: `learnings/<same-number-name>.md`.

## Universal rules (short form — CORE.md is the law)

- **Safety:** never publish to an account the user doesn't own — `git remote -v`
  before any deploy; confirm before delete/overwrite; strip donors before
  rebrands; tell the user before downloads or external sends.
- **Quality:** `scripts/sitecheck.mjs` gates every build (Stage 3) and every
  publish (Stage 7 — CORE rule); Lighthouse is offered at publish, never forced.
  **First run on any machine: `npm install` inside `scripts/` first.** `package.json`
  is committed but `node_modules/` is gitignored (`website-studio/.gitignore:3`), so a
  fresh clone — a second account, a new PC — has the manifest and none of the packages,
  and the gate dies `ERR_MODULE_NOT_FOUND` at the moment it is supposed to protect a
  publish. It passes here only because the packages happen to be installed on this one
  machine. Hit 2026-09-25 on the Darjeeling job; checks were run by hand in the browser
  instead, which is not the gate.
- **Tokens:** one stage per job; grep section markers instead of re-reading
  whole HTML files; never re-paste a file — edit in place, show only the
  diff; screenshot crops at 1280px; score with scripts/compare.mjs before
  looking (≤2% = pass); 3 fix rounds, then ask.
- **Style:** plain language; PowerShell syntax; one line of "what this does"
  before each command.

## Built-site conventions (why edits stay cheap)

Every page this skill builds carries grep-able markers:

`<!-- ══ SECTION: Hero ══ -->` … `<!-- ══ END: Hero ══ -->`

plus a content-map comment at the top of the file listing its sections in
order. Stage 6 relies on these to edit 30 lines instead of reading 1,600.

## Learning hook (end of every job)

Run the CAPTURE / CURATE steps in `learnings/README.md`:

1. One line per correction / failure / win → `learnings/JOURNAL.md`.
2. At job end (or when the journal is full), curate into the stage's
   learnings file — add / merge / prune / promote only.
3. Every self-edit is a commit in the master repo: `learn(stage-n): …`.
   Never edit `CORE.md`.

Master repo: **this folder is the master** — `~/.claude/skills/website-studio/`,
versioned in the `claude-skills` repo. Edit here; commit from inside `skills/`.
This line used to name `...\Downloads\website-studio\` and say to edit that copy
first and re-copy back. No such folder exists on C: or D: (Downloads on this
machine is `D:\Download`), so anyone following it edited nothing and lost the
change. Checked 2026-09-25: there is no second copy anywhere.
