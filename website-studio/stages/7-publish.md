# Stage 7 — Publish

Put the site live — **only** to something the user owns, **only** after the
quality gate and the user's explicit yes. Order is fixed.

## Copy this checklist

```
Publish Progress:
- [ ] Ownership check (git remote -v + .netlify) — STOP on foreign
- [ ] Quality gate (sitecheck.mjs) — FAILs fixed or owner-waived
- [ ] Lighthouse offered (optional)
- [ ] Local preview confirmed by user
- [ ] Explicit "yes" to deploy
- [ ] Deploy
- [ ] Verify live + git tag
```

## 1. Ownership check (always first)

```powershell
# Shows where this folder would push/deploy to
git -C "<site>" remote -v
```

- Remote exists and it isn't the user's → **STOP.** Show it: "This folder is
  still connected to `github.com/<someone-else>/…` — deploying would publish
  to *their* site. Remove it first?" Do not proceed until fixed.
- Also check `.netlify\state.json` — a leftover `siteId` means the Netlify
  CLI would deploy to someone else's site. Same rule: STOP, show, fix.

## 2. Quality gate (CORE rule — never skip silently)

```powershell
# ~18 checks: alt text, contrast, headings, meta/OG, links, focus, motion
node "C:\Users\MIS Lakshman\Downloads\website-studio\scripts\sitecheck.mjs" "<site>\index.html"
```

Any **FAIL** → fix it, or show the table and get the owner's explicit
waiver. WARNs → list them; owner's call.

## 3. Lighthouse (optional — offer, never force)

Google's own audit: four scores (target ≥90) + Core Web Vitals
(LCP ≤2.5s, INP ≤200ms, CLS ≤0.1). One-time install ~120 MB
(`Push-Location …\scripts; npm i lighthouse; Pop-Location`).

```powershell
# Serve locally (Lighthouse needs http), audit, stop the server
$s = "C:\Users\MIS Lakshman\Downloads\website-studio\scripts"
$srv = Start-Process node -ArgumentList "`"$s\serve.mjs`" `"<site>`" 8080" -PassThru -WindowStyle Hidden
$env:CHROME_PATH = @('C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','C:\Program Files\Microsoft\Edge\Application\msedge.exe') | Where-Object { Test-Path $_ } | Select-Object -First 1
Push-Location $s; npx lighthouse http://127.0.0.1:8080/index.html --quiet --chrome-flags="--headless=new"; Pop-Location
Stop-Process -Id $srv.Id
```

Report the four scores; anything <90 is a finding, not a blocker. Known
quirk: chrome-launcher may print an EPERM temp-dir cleanup error AFTER the
report is written — the audit still succeeded; check for the report first.

## 4. Local preview (see it before the world does)

```powershell
# Opens the site in your browser — nothing goes online
Start-Process "<site>\index.html"
```

User confirms it looks right. Any doubt → back to Stage 4/6 first.

## 5. Choose a home (one line each)
- **Netlify drag-and-drop** — easiest: drop the folder on
  app.netlify.com/drop, get a URL instantly (needs a free account).
- **Netlify CLI** — repeatable deploys: `netlify deploy --prod` (login once).
- **GitHub Pages** — free, tied to a GitHub repo the user owns.

## 6. Confirm, then go

Publishing sends the files to an outside service — say so plainly and get
an explicit **yes** first (owner rule; no exceptions, even for "just a test").

## 7. Verify live

Open the live URL; confirm it loads and matches the local preview (hero +
one inner section). Report the URL. If the site is a git repo, tag it:
`git -C "<site>" tag published-YYYY-MM-DD`.

## Lessons

Check `learnings/7-publish.md` before starting.
