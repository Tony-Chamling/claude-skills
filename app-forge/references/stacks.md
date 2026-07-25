# Stacks — picker, run/verify moves, security floor

**Default to the simplest thing that fully does the job.** Climb only when a rung
genuinely can't: needs data that outlives one browser? needs logins? needs other
people to reach it over the internet? Otherwise stay low.

## Pick the simplest stack that fits

| Need | Stack | Why |
|---|---|---|
| One screen, no accounts, offline or free public API | **Single-file HTML** (default) | Double-click / `Start <App>.bat`; nothing to install |
| Lives inside the owner's Google Sheets/Forms/Drive world | **Google Apps Script web app** | Free, hosted by Google, no server |
| Real backend, build step, multiple pages/components | **Node/React** | Only when genuinely needed |
| Data crunching, file batch jobs, local automation | **Python script** | Simple, no UI |
| Logins, shared data, multiple users | **Supabase/Firebase + HTML/React** | Triggers the risk conversation (below) |

## Run & verify moves per stack (never invent a command)

- **Single-file HTML** — L1: loads without parse errors. L2: run the logic headlessly
  (node + jsdom if installed — installing it is an internet fetch, flag first). L3
  (**preferred here**): add the app folder to `.claude/launch.json` as a
  `py -m http.server <port> --directory <folder>` entry, `preview_start` it, then
  verify oracle checks via DOM reads and a screenshot. Launcher: `Start <App>.bat`
  containing `@echo off` + `start "" "%~dp0<app>.html"`.
- **Google Apps Script** — L1: editor saves / `clasp push` compiles clean. L2: run a
  test function with `Logger` assertions. L3: open the deployed web-app URL in the
  preview. Deploy: editor → Deploy → Web app (explain each click). **Pitfall:** a new
  OAuth scope makes the web app hang on load until the owner re-authorizes — warn and
  walk through re-auth after any scope change.
- **Node/React** — L1: `npm run build` clean. L2: component/logic tests (vitest/jest).
  L3: dev server via `.claude/launch.json` + preview tools.
- **Python** — L1: `py -m py_compile`. L2: `py test_<app>.py` asserts. L3: run on real
  input files and inspect the real output.
- **Supabase/Firebase** — as the front-end stack above, plus: L2 must stub the service;
  L3 uses a throwaway test account, never the owner's real data.

## Security floor (non-negotiable, all stacks)

1. **No secret keys in delivered files.** Service-role keys, API secrets, passwords —
   never. If a key is unavoidable, it goes in server-side config the owner controls,
   and say so plainly.
2. **Public-by-design keys still carry rules.** A Supabase anon key may ship
   client-side ONLY with Row Level Security enabled — check it, and tell the owner
   what it means in one line. Same for Firebase rules.
3. **`textContent`, not `innerHTML`,** for anything typed by a user or fetched from
   the internet. `innerHTML` only for static strings written by us.
4. **No `eval`, no `Function(string)`,** ever.
5. **HTTPS endpoints only.**
6. **Auth/database features trigger the risk conversation first:** one plain
   paragraph — "this stores real data online; here's where it lives, what it costs,
   what happens if the account lapses" — before any building.

## Cost & account flags (say before they hit it)

- Free, no account: Open-Meteo, exchangerate.host, GitHub Pages hosting.
- Free tier but needs an account (and can start billing later): Supabase, Firebase,
  Netlify, Google Cloud beyond Apps Script quotas.
- Anything metered (paid APIs): named, with the price page, before building.
- Installing a package (`npm install …`, `pip install …`) is an internet fetch — say
  so in one line first.
