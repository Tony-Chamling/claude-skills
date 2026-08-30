# Stacks — picker, run commands, security floor

## Pick the simplest stack that fits

| Need | Stack | Why |
|---|---|---|
| One screen, no accounts, works offline or with a free public API | **Single-file HTML** (default) | Opens by double-click / `Start <App>.bat`; nothing to install |
| Lives inside the owner's Google Sheets/Forms/Drive world | **Google Apps Script web app** | Free, hosted by Google, no server |
| Real backend, build step, multiple pages/components | **Node/React** | Only when genuinely needed |
| Data crunching, file batch jobs, local automation | **Python script** | Simple, no UI |
| Logins, shared data, multiple users | **Supabase/Firebase + HTML/React** | Triggers the risk conversation (below) |

Never invent a run command. These are the run/verify moves per stack:

- **Single-file HTML** — L1: load parses; L2: jsdom + stubbed `fetch`, both/all main
  branches; L3: open in a real browser. Launcher: `Start <App>.bat` containing
  `@echo off` + `start "" "%~dp0<app>.html"`.
- **Google Apps Script** — L1: `clasp push` compiles / editor saves clean; L2: run a
  test function with Logger assertions; L3: open the deployed web-app URL. Deploy:
  editor → Deploy → Web app (explain each click).
- **Node/React** — L1: `npm run build` clean; L2: component/logic tests (vitest/jest);
  L3: `npm run dev` in a real browser.
- **Python** — L1: `python -m py_compile`; L2: `python test_<app>.py` asserts;
  L3: run it on real input files.
- **Supabase/Firebase** — as the front-end stack above, plus: L2 must stub the
  service; L3 uses a throwaway test account, never the owner's real data.

## Security floor (non-negotiable, all stacks)

1. **No secret keys in delivered files.** Service-role keys, API secrets, passwords —
   never. If a key is unavoidable, it goes in server-side config the owner controls,
   and say so plainly.
2. **Public-by-design keys still carry rules.** A Supabase anon key may ship client-side
   ONLY with Row Level Security enabled — check it, and tell the owner what it means in
   one line. Same for Firebase rules.
3. **`textContent`, not `innerHTML`,** for anything typed by a user or fetched from the
   internet. `innerHTML` only for static strings written by us.
4. **No `eval`, no `Function(string)`,** ever.
5. **HTTPS endpoints only.**
6. **Auth/database features trigger the risk conversation first:** one plain paragraph —
   "this stores real data online; here's where it lives, what it costs, what happens if
   the account lapses" — before any building.

## Cost flags (say before they hit it)

- Free, no account: Open-Meteo, exchangerate.host, GitHub Pages hosting.
- Free tier but needs an account (and can start billing later): Supabase, Firebase,
  Netlify, Google Cloud beyond Apps Script quotas.
- Anything metered (paid APIs): named, with the price page, before building.
