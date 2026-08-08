# office-organiser — handoff

Standalone. Assumes no memory file and no prior conversation.

Owner: Tony Chamling, MIS/accounts at VK Shah Group. Windows 11, PowerShell,
non-coder — he directs, you write the code. Explain commands in one line.

## What this skill is

Organises messy folder trees on Google Drive or local Windows, without losing
anything. Pipeline: **inventory (read-only) → understand what structure already
exists → propose a plan → human approves rows → apply only approved rows → undo
log → learn.** It never deletes; the strongest action is moving to `Review`.

Installed at `C:\Users\MIS Lakshman\.claude\skills\office-organiser\`.
Portable package: `D:\office-organiser.skill`.

| Path | What |
|---|---|
| `SKILL.md` | The workflow. Read first. |
| `engines/local-organise.ps1` | `-Mode Inventory\|Apply\|Undo` |
| `engines/drive-organiser.gs` | Apps Script: `runInventory` / `applyPlan` / `undoLastRun` / `cancelRun` |
| `reference/safety.md` | Read every run. Short, and it is the scar tissue. |
| `reference/dedupe.md`, `taxonomies.md` | Duplicate method; folder/naming conventions |
| `scripts/playbook.py` | `show \| learn \| confirm \| contradict \| list` — the learning loop |

Run `python scripts/playbook.py show` before proposing anything. 12 lessons as of
2026-07-25.

## Done on 2026-07-25 — local

`D:\Download` organised. 4,596 files scanned, 4,396 skipped as dependency/backup
folders, 48 actions applied. Root now has zero loose files:
Images 15, Archives 7, Documents 6, Spreadsheets 5, Scripts and notes 4,
Installers 2, Review 9.

`Review` still needs Tony's eyes — 7 Quick Heal logs, a `.DS_Store`, and
`donna-setup-wizard.zip`. Nothing was deleted.

Reversible:
```
powershell -File "C:\Users\MIS Lakshman\.claude\skills\office-organiser\engines\local-organise.ps1" -Path "D:\Download" -Mode Undo
```

**Deliberately untouched:** `shared-spreadsheet`, `WEB-live`, `WEB-improved`
(live VKSG HR Suite deploy + working copies — 48 "duplicates" between them are
intentional), and `C:\Users\MIS Lakshman` (holds 11 git repos, AppData and
Windows special folders — never bulk-organise it).

## OUTSTANDING — the Drive job

Nothing has been done on Drive. Tony is picking this up from a different Claude
account. Before you touch anything, know these five things:

1. **Target folder is "Audits"**, id `1YR9MzdtuJfRbjIl6wcHCYwK_EBTRdCNq`,
   **owned by mohitshah.in@gmail.com** (Mohit Sir — Tony's boss). Tony has access,
   not ownership. It needs Mohit's sign-off before anything moves.
2. **It is already correctly organised**: `AUDIT FY 2018-2019` … `FY 2026-2027`
   at depth 1, then a company folder (VKA Developers, Cocetra Tradelink, SIPL,
   MDPL, Darjeeling Public School …). The original request was "sort by year, then
   by file" — that structure already exists. Do not rebuild it.
3. **The file dates are worthless.** The whole tree was bulk-uploaded on
   2025-10-04, so `modifiedTime` says 2025–26 for nine years of documents. Sorting
   by date collapses the archive into two folders while appearing to succeed.
   Take the year from the containing folder instead.
4. **Do not copy the tree.** An earlier script proposed `makeCopy` into Tony's own
   Drive as a "safe working copy" — that would make him owner of a private
   duplicate of the company's audit history, including a file named
   `Password.xlsx` at the root. Reorganise in place with an undo log, or not at all.
5. **Do not use the Drive MCP connector for this.** It is authenticated as
   `vivekagarwal@vkshahgroup.com`, not Tony's `mis@vkshahgroup.com`, so everything
   done through it happens as Vivek. It would also pull thousands of filenames into
   the conversation, which SKILL.md forbids — an archive is a report, not context.
   Use the Apps Script engine; it writes a Sheet.

**Who runs which phase** (settled 2026-07-25, not yet executed):

- `runInventory` needs **read** access only. Tony can run it from `mis@` with no
  sign-off from anyone — it changes nothing in the Audits folder. It does create a
  report Spreadsheet listing company filenames and paths in Tony's own Drive; that
  is the intended deliverable, and it holds no file *contents*.
- `applyPlan` needs **ownership**. The tree is owned by `mohitshah.in@gmail.com`
  and `vivekagarwal@vkshahgroup.com`, so if Tony runs it most rows throw and the
  run is mostly a list of permission failures. The apply has to be run by an owner,
  after Mohit has approved the plan. Expect the real sequence to be: Tony produces
  the report → Mohit reads the Plan tab → an owner account runs `applyPlan`.

The real cleanup targets there (not year-sorting): zip files sitting beside their
own extracted folders; the same company spelled differently across years
(`Cocetra Tradelink Pvt. Ltd` / `CTPL`, `Darjeeling Public School` / `DJPS`,
`HEMPL` / `hempl`); loose files at the FY-folder roots; `Thumbs.db`. Also
`Inter-Parties Balances Recon1.xlsx` exists at two sizes (17,320 and 20,589 bytes)
— those are two drafts, not duplicates. Never auto-merge.

Also mention `Password.xlsx` in a shared audit folder to Tony as a security matter,
separate from the tidying.

**Route:** set `ROOT_FOLDER_ID` in `engines/drive-organiser.gs`, enable the Drive
API advanced service (Services → + → Drive API — needed for md5Checksum), run
`runInventory`. It is read-only and produces a report Sheet with a Plan tab.

## Also open

`D:\` root holds 24 loose files (listed read-only 2026-07-25, nothing moved):

- 6 Quick Heal logs — `!!CpaOl_qhlogs.txt`, `!qhlogs.doc`, `1hFQ8kx_qhlogs.csv`,
  `aWvKjkU_qhlogs.doc`, `tVAi9jq_qhlogs.log`, `zgJMiLP_qhlogs.xls`. Same family as
  the 7 already sitting in `D:\Download\Review`.
- 2 personal ID documents — `aadhar.pdf`, `EAadhaar_*.pdf`. **Do not file these
  without asking**, and they are worth moving off a drive root regardless.
- 5 Business Autopilot / AI workshop PDFs (source material for autopilot-animation)
- 4 skill packages + `fms-walkthrough.zip`
- 3 brand images — `LOGO.jpeg`, `vk-shah-logo.png`, `LOAN.jpeg`
- `beyond candlesticks ( PDFDrive ).pdf` (12 MB, stock-trading-playbook source),
  `offer-letter-preview.html`

Do **not** point `local-organise.ps1` at `D:\` — it recurses, and it would re-scan
the 4,596 files of `D:\Download` plus `Knowledge-Vault` and `Claude-Migration`.
Either extend `-ExcludePattern` to cover those three, or just file 24 files by hand.

## Two defects — fixed in BOTH engines as of 2026-07-25 evening

Previously recorded here as "already fixed", which was only true of
`local-organise.ps1`. `drive-organiser.gs` was written three hours earlier and
still carried the second one. Both engines now have both fixes.

- The version check must treat **differing file size** as proof of difference, not
  only a differing hash. The size-first dedupe funnel never hashes files with a
  unique size, so a hash-only check misses most version pairs. (On Drive the
  equivalent gap is a file with no `md5Checksum` at all.)
- The apply step must track file IDs / paths it has already acted on. One file can
  legitimately appear in two plan rows — a zip can be both a byte-identical
  duplicate and the twin of its own extracted folder. The second row otherwise
  moves an already-moved file and appends an undo row whose "from parent" is the
  Review folder, **which silently breaks undo.** That is the real cost, not the
  spurious failure message.

`D:\office-organiser.skill` **was** stale — it shipped the 604-line `.gs` without
either fix, for two weeks. Rebuilt 2026-08-08; both engines in the package are now
byte-identical to the installed ones, verified by comparison, and the package keeps
`office-organiser/` as its top-level folder.

It stayed stale because **the rebuild command recorded here could never run.**
`Compress-Archive` rejects any extension but `.zip` ("`.skill` is not a supported
archive file format"), and `-Path ...\office-organiser\*` would also have flattened
`SKILL.md` to the zip root, which is the wrong shape for a `.skill`. Use this
instead — it preserves the folder and skips `__pycache__`:

```
python -c "import zipfile,pathlib; src=pathlib.Path(r'C:\Users\MIS Lakshman\.claude\skills\office-organiser'); out=pathlib.Path(r'D:\office-organiser.skill'); z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED); [z.write(f, f.relative_to(src.parent)) for f in sorted(src.rglob('*')) if f.is_file() and '__pycache__' not in f.parts]; z.close(); print(out.stat().st_size,'bytes')"
```

The skill is also in git now — `github.com/Tony-Chamling/claude-skills`. The engines
were **not** in the 2026-07-25 initial commit (only `SKILL.md` and `reference/`
were), so until 2026-08-08 a restore from GitHub would have produced a skill with
no engines. Git is the real backup; the `.skill` zip is a convenience copy that
drifts unless deliberately rebuilt.
