# hiring-kit — design spec (2026-09-28)

## The bet (shape-first, decided 2026-09-28)

```
PROBLEM   : VKSG opens 4-5 roles a month. JDs are copied from Naukri/Google and edited —
            generic, not VKSG's, inconsistent role to role, and nothing downstream
            (posts, screening, interview) is tied to them.
APPETITE  : One weekend.
SOLUTION  : A Claude skill. One role spec (JSON) -> JD .docx, Interview Scorecard .docx,
            Posting Pack .md (LinkedIn post, Naukri fields, screening questions,
            dashboard entry card). Role library so repeat roles are quick. Lint that
            blocks discriminatory wording, invented salary, and drift between outputs.
RABBIT    : Salary. No reliable free Indian pay source -> HR supplies CTC or it prints
            "Not disclosed". The skill never invents a number.
NO-GOS    : no writes to the live "VKSG HR Data" sheet · no auto-posting · no resume
            screening/ranking · no app, no deploy · no payroll/attendance/leave ·
            no JD text on the careers page (server has no field; separate bet) ·
            no Hindi/Bengali versions
BET       : GO — one weekend — 2026-09-28
```

**Operator:** Tony now (Claude Code), HR possibly later (Claude Code or claude.ai).
So: outputs are plain files HR opens without Claude; no absolute paths in scripts;
only python-docx (present here and in claude.ai's sandbox) as a dependency.

## Design principle — one spec, every output rendered from it

The single failure the bet names is drift: JD says one thing, post another, the
interview tests a third. Therefore Claude writes exactly one artifact per role —
`roles/<slug>.json` — and scripts render every output from it. Claude never writes
a docx or post by hand. Consistency is by construction, then **checked** by lint.

## Files

```
hiring-kit/
  SKILL.md                       workflow + rules
  references/company-profile.md  real VKSG facts, filled by Tony; <<FILL>> = unknown
  references/jd-craft.md         how to write each spec field well (Indian context)
  references/spec-schema.md      every spec field, type, limits
  roles/                         the role library — one <slug>.json per role
  scripts/lint_spec.py           spec -> list of violations; exit 1 if any
  scripts/build_pack.py          spec -> 3 files in an output folder (runs lint first)
  scripts/verify_pack.py         reads the built docx XML + md; asserts content present
  tests/fixtures/*.json          good + deliberately bad specs
  tests/test_hiring_kit.py       pytest
```

## Spec schema (summary; full in references/spec-schema.md)

- `role` (title), `slug`, `department`, `company` (which VKSG entity/division),
  `location`, `work_mode` (Office | Site | Field | Hybrid), `employment_type`
  (Full-time | Part-time | Contract | Internship), `openings` (int ≥1),
  `priority` (High | Medium | Low), `reports_to`, `experience` {min,max} years,
  `qualification`
- `ctc`: {min_lpa, max_lpa, source: "HR"} **or** the string `"Not disclosed"`
- `notice_period_ok` (e.g. "Immediate to 30 days")
- `purpose`: one-sentence why the role exists
- `outcomes[]`: 3–6 "what success looks like in the first 6–12 months"
- `responsibilities[]`: 4–8
- `must_have[]`: 1–6, each `{id, text}`
- `nice_to_have[]`: 0–5
- `competencies[]`: 3–6, each `{name, traces_to: [must_have ids], look_for, red_flag}`
- `screening[]`: each `{q, traces_to: must_have id, good_answer}`
- `benefits[]`: optional, only real ones
- `apply`: how to apply (careers page URL / email) — from company profile

## Lint rules (each failure names field + rule; build refuses until clean)

| Code | Rule |
|---|---|
| L1 | Required fields present, enums valid, counts within limits |
| L2 | Discriminatory text anywhere: gendered pronouns/titles, gender preference, age limits, marital status, religion/caste/community, "local candidates only", physical appearance. Word-boundary regex, case-insensitive |
| L3 | Salary: `ctc` must be `"Not disclosed"` or carry `source:"HR"`; any ₹/LPA/lakh figure elsewhere in the text fails |
| L4 | Traceability: every competency traces to ≥1 existing must_have id; every must_have is traced by ≥1 competency AND ≥1 screening question |
| L5 | No Job Code (`VKSG-\d+`) or Candidate ID anywhere — server issues them |
| L6 | Company profile has no `<<FILL>>` in fields the JD uses (else "About" is blocked) |
| L7 | Rendered LinkedIn post ≤ 3000 chars; Naukri title ≤ 100 chars; Naukri key skills ≤ 12 |

## Outputs (folder `<out>/<slug>-<YYYY-MM-DD>/`)

1. `JD - <Role>.docx` — house style (Calibri, navy 1F3864, A4, 1" margins, DXA
   widths): title, key-facts table, About VKSG, purpose, outcomes, responsibilities,
   must-have, nice-to-have, what we offer, how to apply. Equal-opportunity line.
2. `Interview Scorecard - <Role>.docx` — candidate/interviewer/date header; one row per
   competency: name, what good looks like, red flag, score 1–4, evidence notes;
   total + recommendation boxes.
3. `Posting Pack - <Role>.md` — LinkedIn post; Naukri fields block; screening
   questions with good-answer notes (internal only, clearly labelled); dashboard
   entry card (Role, Department, Openings, Priority, Location, Employment Type —
   typed into the HR dashboard's add form, which issues the Job Code).

## Error handling

- Lint violations -> printed list, exit 1, nothing written.
- Missing company profile facts -> L6 names the exact field.
- Output folder exists -> new folder gets `-2`, `-3`… never overwrites.
- Windows console: all stdout written UTF-8 (cp1252 trap).

## Testing

- pytest: good fixture lints clean; each bad fixture fails with its expected code
  (L2 gender, L2 age, L3 invented salary, L4 orphan must-have, L4 dangling trace,
  L5 job code, L6 FILL). A guard must say NO.
- Build smoke: good fixture -> 3 files; verify_pack reads docx XML and asserts every
  competency name, every must-have, role title present; tables use `w:type="dxa"`.
- Dogfood: one real VKSG role built end-to-end before exit.
