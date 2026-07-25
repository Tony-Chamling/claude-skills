# Heavy data without heavy context

## Rule of thumb

Over ~500 lines? Don't read it whole. A 20,000-line dump ≈ 200K tokens — most of a context window on one careless read. Extract; never ingest.

## Extraction patterns

Claude Code tools: `Grep` with `head_limit`, `Read` with `offset`/`limit`. Shell equivalents when driving commands:

```powershell
# errors only, capped
Select-String -Path app.log -Pattern "ERROR|FAIL" | Select-Object -First 40
# first / last N lines
Get-Content big.txt -TotalCount 30
Get-Content big.txt -Tail 30
```

## Logs: query via SQLite instead of reading

For any log worth more than one grep, use [scripts/logq.py](../scripts/logq.py) — it ingests the log into SQLite once, then answers targeted questions in a handful of lines:

```powershell
python logq.py app.log errors          # grouped ERROR/WARN summary (repeats collapsed)
python logq.py app.log around 3481     # 11-line window around a line number
python logq.py app.log grep "checkout" # matching lines, capped at 40
```

Proven flow on a 5,000-line log: `errors` → 4-line grouped summary → `around <line>` → root cause reported with line numbers. **~200 tokens consumed vs ~60K for a raw read.** Copy the script into the project (e.g. `scripts/`) when a project deals with logs regularly, and mention it in CLAUDE.md so Claude reaches for it by itself.

## Noisy commands: errors-only filters

A test suite printing 612 lines has ~4 lines that matter. Filter before it reaches context:

```powershell
npm test 2>&1 | Select-String "FAIL|Error|✗|✕" -Context 0,3 | Select-Object -First 30
```

That's a ~99% cut on typical output. Optional dedicated tool: **rtk** (`rtk err npm test`) does this filtering automatically — mac/linux via `brew install rtk-ai/tap/rtk`; after `rtk init`, one line in CLAUDE.md ("Run tests with: `rtk err npm test`") makes Claude choose the filtered path by itself. On Windows, the `Select-String` pattern above does the same job; put it in CLAUDE.md the same way:

```markdown
## This project
Run tests with: npm test 2>&1 | Select-String "FAIL|Error" -Context 0,3 | Select-Object -First 30
```

## Structured dumps (CSV / JSON / exports)

Load into a script (sqlite3, pandas, or plain Python) and print **grouped summaries and answers**, not rows. If the user pastes or points at a big dump, write a small query script instead of reading the file. Ask questions *of* the data; never paste the data to ask questions *about* it.
