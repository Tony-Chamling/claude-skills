# Librarian Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a read-only subagent that answers "where does X live, do I already have it, will it conflict, is it stale" over 256 knowledge units, at ~50 tokens of main-session cost when idle.

**Architecture:** A PowerShell indexer compresses 1,322 KB across seven sources into a ~49 KB tab-separated catalogue with precomputed collision/staleness facts. A `SessionStart` hook rebuilds it incrementally. A `UserPromptSubmit` hook greps it and injects at most 600 characters of pointers. A haiku subagent with `tools: Read, Glob, Grep` reads the catalogue in its own isolated context and answers from it.

**Tech Stack:** Windows PowerShell 5.1 (no pwsh 7, no Pester — hand-rolled assert helper), git 2.x on PATH, Claude Code 2.1.233 subagents + hooks.

**Spec:** `docs/specs/2026-08-15-librarian-agent-design.md`

## Global Constraints

- **PowerShell 5.1 only.** No ternary `?:`, no `??`, no `?.`, no `-AsHashtable`. `pwsh` is not installed.
- **No BOM in generated files.** Use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`. `Set-Content -Encoding utf8` writes a BOM on 5.1 and corrupts first-line grep.
- **Never `2>&1` on native exes** (git). It wraps stdout lines in ErrorRecords and sets `$?` false on exit 0.
- **Code lives in the git repo, data does not.** Scripts: `C:\Users\MIS Lakshman\.claude\skills\tools\librarian\` (inside `claude-skills`, versioned). Generated data: `C:\Users\MIS Lakshman\.claude\index\` (outside any repo, regenerable, never committed). *This deviates from spec §3, which put both under `~/.claude/index/` — that path is not a git repo and edits there are permanent with no undo.*
- **`tools\` contains no `SKILL.md`**, so Claude Code will not register it as a skill and it costs zero description slots.
- **`OpenMontage` is hard-excluded** from every walk. 10,828 files / 489 MB, and it is someone else's clone.
- **Router emission is capped at 600 characters.** This cap is never widened; tune the score threshold instead.
- **Phase 1 agent has no write tool.** `tools: Read, Glob, Grep` — the capability is absent, not merely discouraged.
- **Index record separator is TAB.** Every field is sanitized (tab/CR/LF → space, whitespace collapsed). Empty fields are written `-`, never blank.
- Run every test with `powershell -NoProfile -ExecutionPolicy Bypass -File <path>`.

---

## File Structure

| File | Responsibility |
|---|---|
| `tools\librarian\lib\Frontmatter.ps1` | Parse YAML frontmatter including `>`, `>-`, `\|` block scalars. Pure function, no I/O. |
| `tools\librarian\lib\Sanitize.ps1` | Field sanitization, truncation, stopword tokenizing. Pure functions. |
| `tools\librarian\lib\Cards.ps1` | One card-builder per `kind`. Consumes Frontmatter + Sanitize. |
| `tools\librarian\lib\Derive.ps1` | `##COLLIDE` / `##STALE` / `##ORPHAN` / `##NODESC` from records. |
| `tools\librarian\build_index.ps1` | Orchestrator: walk roots, incremental reuse, atomic write, log. |
| `tools\librarian\route.ps1` | `UserPromptSubmit` hook. Score, select, cap at 600 chars. |
| `tools\librarian\tests\assert.ps1` | 12-line assert helper. No framework. |
| `tools\librarian\tests\test_*.ps1` | One test file per lib file. |
| `tools\librarian\tests\run_all.ps1` | Runs every `test_*.ps1`, exits non-zero on any failure. |
| `~\.claude\agents\librarian.md` | The subagent definition. |
| `~\.claude\index\library.tsv` | Generated catalogue. Not in git. |
| `~\.claude\index\build.log` | Generated append-only log. Not in git. |

---

## Task 1: Test harness and frontmatter parser

The block-scalar bug is the single most likely silent failure in the whole system (spec §4.2, §9). It gets built first, against the three real files that exhibit it.

**Files:**
- Create: `C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\assert.ps1`
- Create: `C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\run_all.ps1`
- Create: `C:\Users\MIS Lakshman\.claude\skills\tools\librarian\lib\Frontmatter.ps1`
- Test: `C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_frontmatter.ps1`

**Interfaces:**
- Consumes: nothing.
- Produces: `Get-Frontmatter([string]$Text)` → `hashtable` with lowercase-invariant string keys (`name`, `description`, `metadata`). Missing keys are absent, never `$null` entries. `Assert-Equal`, `Assert-True`, `Assert-Match`, `Assert-GreaterThan` from `assert.ps1`.

- [ ] **Step 1: Write the assert helper**

Three guards matter more than the assertions themselves. Without them the suite
reports green over absent code — observed on the first run of this very task,
where `Get-Frontmatter` did not exist and the suite still printed `All 2 passed`
and exited 0, because `$null.Count` is `0` and two assertions expected `0`.

```powershell
# tests\assert.ps1
# Dot-sourced into each test script, so this sets the CALLER's preference.
# Without it a missing function is a non-terminating error and assertions can
# pass vacuously against $null -- a green suite over absent code.
$ErrorActionPreference = 'Stop'
$Error.Clear()

$script:Failures = 0
$script:Passed = 0

function Assert-True($Condition, $Message) {
    if ($Condition) { $script:Passed++; Write-Host "  PASS  $Message" -ForegroundColor Green }
    else { $script:Failures++; Write-Host "  FAIL  $Message" -ForegroundColor Red }
}

function Assert-Equal($Actual, $Expected, $Message) {
    Assert-True ($Actual -eq $Expected) "$Message (got '$Actual', expected '$Expected')"
}

function Assert-GreaterThan($Actual, $Floor, $Message) {
    Assert-True ($Actual -gt $Floor) "$Message (got $Actual, need > $Floor)"
}

function Assert-Match($Actual, $Pattern, $Message) {
    Assert-True ($Actual -match $Pattern) "$Message (pattern '$Pattern')"
}

function Exit-Tests {
    param([int]$MinAssertions = 1)
    # A suite that ran fewer assertions than expected did not really pass.
    if ($script:Passed + $script:Failures -lt $MinAssertions) {
        Write-Host "`nONLY $($script:Passed + $script:Failures) assertions ran, expected at least $MinAssertions -- suite aborted early" -ForegroundColor Red
        exit 1
    }
    if ($Error.Count -gt 0) {
        Write-Host "`n$($Error.Count) unhandled error(s) during run:" -ForegroundColor Red
        Write-Host "  $($Error[0])" -ForegroundColor Red
        exit 1
    }
    if ($script:Failures -gt 0) {
        Write-Host "`n$script:Failures FAILED, $script:Passed passed" -ForegroundColor Red
        exit 1
    }
    Write-Host "`nAll $script:Passed passed" -ForegroundColor Green
    exit 0
}
```

**Every test file must end with `Exit-Tests -MinAssertions <n>`**, where `n` is the
number of assertions that file contains. This is what turns "the script died
halfway" into a failure instead of a pass.

- [ ] **Step 2: Write the failing test**

```powershell
# tests\test_frontmatter.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"

$skills = "C:\Users\MIS Lakshman\.claude\skills"

# Plain single-line description
$fm = Get-Frontmatter (Get-Content "$skills\india-news-tracker\SKILL.md" -Raw)
Assert-Equal $fm['name'] 'india-news-tracker' 'plain: name parsed'
Assert-GreaterThan $fm['description'].Length 100 'plain: description full length'

# Folded block scalar '>-' -- the bug that returns 2 chars with a naive regex
$fm = Get-Frontmatter (Get-Content "$skills\app-forge\SKILL.md" -Raw)
Assert-Equal $fm['name'] 'app-forge' 'folded >-: name parsed'
Assert-GreaterThan $fm['description'].Length 300 'folded >-: description joined across lines'
Assert-Match $fm['description'] 'single-file HTML tools' 'folded >-: later line included'

# Literal block scalar '|'
$fm = Get-Frontmatter (Get-Content "$skills\video-tools\SKILL.md" -Raw)
Assert-GreaterThan $fm['description'].Length 300 'literal |: description joined'
Assert-Match $fm['description'] 'auto-editor' 'literal |: later line included'

# Folded block scalar '>'
$fm = Get-Frontmatter (Get-Content "$skills\gas-dashboard-builder\SKILL.md" -Raw)
Assert-GreaterThan $fm['description'].Length 300 'folded >: description joined'

# No frontmatter at all returns empty, does not throw
$fm = Get-Frontmatter "# Just a heading`n`nSome text."
Assert-Equal $fm.Count 0 'no frontmatter: empty hashtable'

# Null input does not throw
$fm = Get-Frontmatter $null
Assert-Equal $fm.Count 0 'null input: empty hashtable'

Exit-Tests -MinAssertions 10
```

- [ ] **Step 3: Run the test and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_frontmatter.ps1"
```

Expected: **exit code 1**, terminating at `. "$root\lib\Frontmatter.ps1"` with
`CommandNotFoundException`, because `lib\Frontmatter.ps1` does not exist yet.

If instead you see `All 2 passed` and exit 0, the `$ErrorActionPreference = 'Stop'`
line is missing from `assert.ps1` — fix that before going any further. A suite that
greens over absent code will hide every later regression too.

- [ ] **Step 4: Write the parser**

```powershell
# lib\Frontmatter.ps1
function Get-Frontmatter {
    param([string]$Text)
    $fm = @{}
    if ([string]::IsNullOrEmpty($Text)) { return $fm }
    if ($Text -notmatch "(?s)^\s*---\r?\n(.*?)\r?\n---") { return $fm }
    $lines = $Matches[1] -split "\r?\n"
    $key = $null
    $buf = New-Object System.Collections.Generic.List[string]
    foreach ($line in $lines) {
        if ($line -match '^([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)$') {
            if ($key) { $fm[$key] = (($buf -join ' ') -replace '\s+', ' ').Trim() }
            $key = $Matches[1]
            $val = $Matches[2].Trim()
            $buf = New-Object System.Collections.Generic.List[string]
            # '>', '>-', '>+', '|', '|-', '|+' introduce a block scalar: value is on following indented lines
            if ($val -ne '' -and $val -notmatch '^[>|][-+]?$') { $buf.Add($val) }
        }
        elseif ($key -and $line -match '^[ \t]+\S') {
            $buf.Add($line.Trim())
        }
    }
    if ($key) { $fm[$key] = (($buf -join ' ') -replace '\s+', ' ').Trim() }
    return $fm
}
```

Why the second branch requires leading whitespace: a top-level key like `metadata:` ends the previous key's buffer, while its own indented children (`  type: user`) are absorbed into `metadata`'s value. That is sufficient — no card needs structured access below the top level.

- [ ] **Step 5: Run the test and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_frontmatter.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 6: Write the test runner**

```powershell
# tests\run_all.ps1
$fail = 0
Get-ChildItem "$PSScriptRoot\test_*.ps1" | ForEach-Object {
    Write-Host "`n=== $($_.Name) ===" -ForegroundColor Cyan
    & powershell -NoProfile -ExecutionPolicy Bypass -File $_.FullName
    if ($LASTEXITCODE -ne 0) { $fail++ }
}
if ($fail -gt 0) { Write-Host "`n$fail test file(s) FAILED" -ForegroundColor Red; exit 1 }
Write-Host "`nAll test files passed" -ForegroundColor Green
```

- [ ] **Step 7: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): frontmatter parser handling YAML block scalars"
```

---

## Task 2: Sanitization and tokenizing

**Files:**
- Create: `...\tools\librarian\lib\Sanitize.ps1`
- Test: `...\tools\librarian\tests\test_sanitize.ps1`

**Interfaces:**
- Consumes: nothing.
- Produces: `ConvertTo-Field([string]$Value, [int]$MaxLen)` → single-line string, never empty (returns `-`). `Get-Tokens([string]$Text, [int]$Max)` → `string[]` lowercase, ≥4 chars, stopwords removed, deduped, order-preserved.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_sanitize.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Sanitize.ps1"

Assert-Equal (ConvertTo-Field "a`tb" 100) 'a b' 'tab becomes space'
Assert-Equal (ConvertTo-Field "a`r`nb" 100) 'a b' 'CRLF becomes space'
Assert-Equal (ConvertTo-Field "a    b" 100) 'a b' 'runs collapse'
Assert-Equal (ConvertTo-Field "" 100) '-' 'empty becomes dash'
Assert-Equal (ConvertTo-Field $null 100) '-' 'null becomes dash'
Assert-Equal (ConvertTo-Field "abcdefghij" 5) 'abcde' 'truncates to MaxLen'
Assert-True ((ConvertTo-Field "x`ty" 100) -notmatch "`t") 'no tab survives'

$t = Get-Tokens "Build a Google Apps Script dashboard for the sheet" 12
Assert-True ($t -contains 'google') 'token lowercased'
Assert-True ($t -contains 'dashboard') 'content word kept'
Assert-True ($t -notcontains 'the') 'stopword dropped'
Assert-True ($t -notcontains 'for') 'short word dropped'
Assert-Equal ((Get-Tokens "sheet sheet sheet" 12).Count) 1 'deduped'
Assert-True ((Get-Tokens "alpha beta gamma delta epsilon" 2).Count -le 2) 'respects Max'

Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_sanitize.ps1"
```

Expected: `Get-Tokens` / `ConvertTo-Field` not recognized.

- [ ] **Step 3: Implement**

```powershell
# lib\Sanitize.ps1
$script:Stopwords = @(
    'the','and','for','with','that','this','from','into','when','what','your','user','users',
    'use','uses','using','asks','wants','needs','skill','skills','claude','also','have','has',
    'them','they','their','then','than','not','but','are','was','were','will','would','should',
    'can','could','into','onto','over','under','about','after','before','because','been','being',
    'each','more','most','other','some','such','only','same','very','just','like','make','makes'
)

function ConvertTo-Field {
    param([string]$Value, [int]$MaxLen = 140)
    if ([string]::IsNullOrWhiteSpace($Value)) { return '-' }
    $v = $Value -replace "[`t`r`n]", ' '
    $v = ($v -replace '\s+', ' ').Trim()
    if ($v.Length -eq 0) { return '-' }
    if ($v.Length -gt $MaxLen) { $v = $v.Substring(0, $MaxLen) }
    return $v
}

function Get-Tokens {
    param([string]$Text, [int]$Max = 12)
    if ([string]::IsNullOrWhiteSpace($Text)) { return @() }
    $raw = [regex]::Matches($Text.ToLowerInvariant(), '[a-z0-9][a-z0-9\-]{3,}')
    $seen = New-Object System.Collections.Generic.HashSet[string]
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($m in $raw) {
        $w = $m.Value
        if ($script:Stopwords -contains $w) { continue }
        if ($seen.Add($w)) { $out.Add($w) }
        if ($out.Count -ge $Max) { break }
    }
    return $out.ToArray()
}
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_sanitize.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): field sanitization and tokenizer"
```

---

## Task 3: Card builders for file-backed kinds

**Files:**
- Create: `...\tools\librarian\lib\Cards.ps1`
- Test: `...\tools\librarian\tests\test_cards.ps1`

**Interfaces:**
- Consumes: `Get-Frontmatter`, `ConvertTo-Field`, `Get-Tokens`.
- Produces: `New-Card([string]$Kind, [System.IO.FileInfo]$File)` → single TSV line (9 fields, no trailing newline). `Get-Sha8([string]$Path)` → 8 lowercase hex chars. `Get-BodyLinks([string]$Text)` → `string[]` of `[[wikilink]]` targets and referenced `.md` paths, max 10.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_cards.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"
. "$root\lib\Sanitize.ps1"
. "$root\lib\Cards.ps1"

$skills = "C:\Users\MIS Lakshman\.claude\skills"
$mem    = "C:\Users\MIS Lakshman\.claude\projects\C--Users-MIS-Lakshman\memory"

$line = New-Card 'skill' (Get-Item "$skills\app-forge\SKILL.md")
$f = $line -split "`t"
Assert-Equal $f.Count 9 'card has exactly 9 fields'
Assert-Equal $f[0] 'skill' 'field 0 is kind'
Assert-Equal $f[1] 'app-forge' 'field 1 is name'
Assert-GreaterThan $f[7].Length 20 'purpose survives block scalar'
Assert-Match $f[5] '^[0-9a-f]{8}$' 'sha8 is 8 hex chars'
Assert-Match $f[4] '^\d{4}-\d{2}-\d{2}$' 'mtime is yyyy-MM-dd'
Assert-True ($line -notmatch "`r|`n") 'card is single line'
foreach ($x in $f) { Assert-True ($x.Length -gt 0) 'no field is blank' }

$line = New-Card 'memory' (Get-Item "$mem\downloads-on-d-drive.md")
$f = $line -split "`t"
Assert-Equal $f[0] 'memory' 'memory kind'
Assert-GreaterThan $f[7].Length 10 'memory purpose from description'

# Determinism: same file twice yields identical sha8
$a = (New-Card 'skill' (Get-Item "$skills\concise\SKILL.md")) -split "`t"
$b = (New-Card 'skill' (Get-Item "$skills\concise\SKILL.md")) -split "`t"
Assert-Equal $a[5] $b[5] 'sha8 is deterministic'

$links = Get-BodyLinks "See [[deep-solve-skill]] and [[app-forge-skill]] plus ref/guide.md"
Assert-True ($links -contains 'deep-solve-skill') 'wikilink extracted'
Assert-True ($links -contains 'ref/guide.md') 'md path extracted'

Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_cards.ps1"
```

Expected: `New-Card` not recognized.

- [ ] **Step 3: Implement**

```powershell
# lib\Cards.ps1
function Get-Sha8 {
    param([string]$Path)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.IO.File]::ReadAllBytes($Path)
        $hash = $sha.ComputeHash($bytes)
        return ([System.BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant().Substring(0, 8)
    } finally { $sha.Dispose() }
}

function Get-BodyLinks {
    param([string]$Text, [int]$Max = 10)
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($m in [regex]::Matches($Text, '\[\[([^\]\|]+)')) {
        if ($out.Count -ge $Max) { break }
        $v = $m.Groups[1].Value.Trim()
        if ($v -and -not $out.Contains($v)) { $out.Add($v) }
    }
    foreach ($m in [regex]::Matches($Text, '(?<![\w/\\])([\w\-\.]+(?:[/\\][\w\-\.]+)*\.md)')) {
        if ($out.Count -ge $Max) { break }
        $v = $m.Groups[1].Value.Trim()
        if ($v -and -not $out.Contains($v)) { $out.Add($v) }
    }
    return $out.ToArray()
}

function Get-FirstProse {
    param([string]$Text, [int]$MaxLen = 140)
    foreach ($line in ($Text -split "\r?\n")) {
        $t = $line.Trim()
        if ($t -eq '') { continue }
        if ($t -eq '---') { continue }
        if ($t.StartsWith('#')) { continue }
        if ($t.StartsWith('>')) { continue }
        return (ConvertTo-Field $t $MaxLen)
    }
    return '-'
}

function New-Card {
    param([string]$Kind, [System.IO.FileInfo]$File)

    $text = [System.IO.File]::ReadAllText($File.FullName)
    $fm   = Get-Frontmatter $text

    $name = $null
    if ($fm.ContainsKey('name') -and $fm['name']) { $name = $fm['name'] }
    if (-not $name) {
        if ($File.Name -eq 'SKILL.md') { $name = $File.Directory.Name }
        elseif ($File.Name -eq 'HANDOFF.md' -or $File.Name -eq 'CLAUDE.md') { $name = "$($File.Directory.Name)/$($File.BaseName)" }
        else { $name = $File.BaseName }
    }

    $purpose = '-'
    if ($fm.ContainsKey('description') -and $fm['description']) { $purpose = ConvertTo-Field $fm['description'] 140 }
    else { $purpose = Get-FirstProse $text 140 }

    $triggerSrc = "$name $purpose"
    if ($Kind -eq 'handoff' -or $Kind -eq 'claudemd') {
        $heads = ([regex]::Matches($text, '(?m)^##\s+(.+)$') | Select-Object -First 8 | ForEach-Object { $_.Groups[1].Value }) -join ' '
        $triggerSrc = "$name $heads"
    }

    $fields = @(
        $Kind
        (ConvertTo-Field $name 60)
        (ConvertTo-Field $File.FullName 260)
        ([math]::Round($File.Length / 1KB, 1)).ToString()
        $File.LastWriteTime.ToString('yyyy-MM-dd')
        (Get-Sha8 $File.FullName)
        (ConvertTo-Field ((Get-Tokens $triggerSrc 12) -join '|') 200)
        $purpose
        (ConvertTo-Field ((Get-BodyLinks $text 10) -join '|') 200)
    )
    return ($fields -join "`t")
}
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_cards.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): card builder for file-backed kinds"
```

---

## Task 4: Repo cards and the OpenMontage exclusion

**Files:**
- Modify: `...\tools\librarian\lib\Cards.ps1` (append `New-RepoCard`)
- Test: `...\tools\librarian\tests\test_repocards.ps1`

**Interfaces:**
- Consumes: `ConvertTo-Field`, `Get-Tokens`.
- Produces: `New-RepoCard([System.IO.DirectoryInfo]$Dir)` → TSV line with `kind=repo`, or `$null` when the directory is on the exclusion list. `$script:ExcludedRepos` = `@('OpenMontage')`.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_repocards.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"
. "$root\lib\Sanitize.ps1"
. "$root\lib\Cards.ps1"

$line = New-RepoCard (Get-Item "C:\Users\MIS Lakshman\market-tracker")
$f = $line -split "`t"
Assert-Equal $f.Count 9 'repo card has 9 fields'
Assert-Equal $f[0] 'repo' 'kind is repo'
Assert-Equal $f[1] 'market-tracker' 'repo name'
Assert-Match $f[8] 'HANDOFF\.md' 'links include HANDOFF pointer'
Assert-Match $f[8] 'github\.com' 'links include git remote'

# market-news has no remote at all -- must record that, not crash
$line = New-RepoCard (Get-Item "C:\Users\MIS Lakshman\market-news")
$f = $line -split "`t"
Assert-Equal $f[1] 'market-news' 'no-remote repo still carded'
Assert-Match $f[8] 'NO-REMOTE' 'missing remote is recorded explicitly'

# The landmine
Assert-True ($null -eq (New-RepoCard (Get-Item "C:\Users\MIS Lakshman\OpenMontage"))) 'OpenMontage returns null'

Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_repocards.ps1"
```

Expected: `New-RepoCard` not recognized.

- [ ] **Step 3: Implement**

```powershell
# append to lib\Cards.ps1
$script:ExcludedRepos = @('OpenMontage')

function New-RepoCard {
    param([System.IO.DirectoryInfo]$Dir)
    if ($script:ExcludedRepos -contains $Dir.Name) { return $null }

    Push-Location $Dir.FullName
    $remote = & git config --get remote.origin.url
    $last   = & git log -1 --format=%cd --date=short
    Pop-Location
    if ([string]::IsNullOrWhiteSpace($remote)) { $remote = 'NO-REMOTE' }
    if ([string]::IsNullOrWhiteSpace($last))   { $last = '1970-01-01' }

    $topDirs = (Get-ChildItem $Dir.FullName -Directory -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -notmatch '^\.git$|^node_modules$' } |
                Select-Object -First 8 -ExpandProperty Name) -join ' '

    $purpose = '-'
    $readme = Get-ChildItem $Dir.FullName -File -Filter 'README*' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($readme) { $purpose = Get-FirstProse ([System.IO.File]::ReadAllText($readme.FullName)) 140 }

    $links = New-Object System.Collections.Generic.List[string]
    $links.Add($remote)
    foreach ($n in @('HANDOFF.md', 'CLAUDE.md', 'README.md', 'index.html', 'package.json', 'Code.gs')) {
        if (Test-Path (Join-Path $Dir.FullName $n)) { $links.Add($n) }
    }

    $fields = @(
        'repo'
        (ConvertTo-Field $Dir.Name 60)
        (ConvertTo-Field $Dir.FullName 260)
        '0'
        $last
        '00000000'
        (ConvertTo-Field ((Get-Tokens "$($Dir.Name) $topDirs $purpose" 12) -join '|') 200)
        $purpose
        (ConvertTo-Field ($links -join '|') 200)
    )
    return ($fields -join "`t")
}
```

`mtime` for a repo card is the **last commit date**, not a file timestamp — that is what `##STALE` compares against.

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_repocards.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): repo cards with OpenMontage exclusion"
```

---

## Task 5: Incremental build orchestrator

**Files:**
- Create: `...\tools\librarian\build_index.ps1`
- Test: `...\tools\librarian\tests\test_build.ps1`

**Interfaces:**
- Consumes: every `lib\*.ps1`.
- Produces: `C:\Users\MIS Lakshman\.claude\index\library.tsv` and `build.log`. Accepts `-IndexDir <path>` so tests write to a scratch directory instead of the live index.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_build.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$scratch = Join-Path $env:TEMP "librarian-test-$PID"
New-Item -ItemType Directory -Path $scratch -Force | Out-Null

$sw = [System.Diagnostics.Stopwatch]::StartNew()
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch
$cold = $sw.Elapsed.TotalSeconds
Assert-Equal $LASTEXITCODE 0 'cold build exits 0'

$tsv = Join-Path $scratch 'library.tsv'
Assert-True (Test-Path $tsv) 'library.tsv created'

$lines   = Get-Content $tsv
$records = $lines | Where-Object { -not $_.StartsWith('##') }
Assert-GreaterThan $records.Count 250 'at least 250 records'
Assert-True ((Get-Item $tsv).Length -lt 61440) 'index under 60 KB'
Assert-True ($cold -lt 20) "cold build under 20s (was $cold)"

# No BOM -- first byte must be 'k' of 'kind' or a record's kind field
$bytes = [System.IO.File]::ReadAllBytes($tsv)
Assert-True ($bytes[0] -ne 0xEF) 'no UTF-8 BOM'

# Every record has exactly 9 fields, no blanks
$bad = 0
foreach ($r in $records) { $f = $r -split "`t"; if ($f.Count -ne 9) { $bad++ }; foreach ($x in $f) { if ($x.Length -eq 0) { $bad++ } } }
Assert-Equal $bad 0 'every record has 9 non-empty fields'

# Spec section 10 criterion 4
Assert-Equal (($records | Where-Object { $_ -match 'OpenMontage' }).Count) 0 'OpenMontage absent'

# Spec section 10 criterion 3 -- the block-scalar regression guard
$short = $records | Where-Object { $_ -match "^skill`t" } | Where-Object { ($_ -split "`t")[7].Length -le 20 }
Assert-Equal $short.Count 0 'every personal skill has a purpose over 20 chars'

# Warm build reuses
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch
$warm = $sw.Elapsed.TotalSeconds
Assert-True ($warm -lt 3) "warm build under 3s (was $warm)"
Assert-True (Test-Path (Join-Path $scratch 'build.log')) 'build.log written'

Remove-Item $scratch -Recurse -Force
Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_build.ps1"
```

Expected: build_index.ps1 not found.

- [ ] **Step 3: Implement**

```powershell
# build_index.ps1
param([string]$IndexDir = "C:\Users\MIS Lakshman\.claude\index")

$ErrorActionPreference = 'Stop'
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$here = $PSScriptRoot
. "$here\lib\Frontmatter.ps1"
. "$here\lib\Sanitize.ps1"
. "$here\lib\Cards.ps1"

if (-not (Test-Path $IndexDir)) { New-Item -ItemType Directory -Path $IndexDir -Force | Out-Null }
$tsv = Join-Path $IndexDir 'library.tsv'
$log = Join-Path $IndexDir 'build.log'

# --- load previous index, keyed by path ---
$prev = @{}
if (Test-Path $tsv) {
    foreach ($line in [System.IO.File]::ReadAllLines($tsv)) {
        if ($line.StartsWith('##')) { continue }
        $f = $line -split "`t"
        if ($f.Count -eq 9) { $prev[$f[2]] = @{ Line = $line; MTime = $f[4] } }
    }
}

$home_    = "C:\Users\MIS Lakshman"
$records  = New-Object System.Collections.Generic.List[string]
$scanned  = 0
$reread   = 0

function Add-FileRecord {
    param([string]$Kind, [System.IO.FileInfo]$File)
    $script:scanned++
    $stamp = $File.LastWriteTime.ToString('yyyy-MM-dd')
    if ($prev.ContainsKey($File.FullName) -and $prev[$File.FullName].MTime -eq $stamp) {
        $records.Add($prev[$File.FullName].Line)
        return
    }
    $script:reread++
    $records.Add((New-Card $Kind $File))
}

# --- skills ---
foreach ($f in (Get-ChildItem "$home_\.claude\skills" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\docs\\|\\tools\\' })) { Add-FileRecord 'skill' $f }

foreach ($f in (Get-ChildItem "$home_\.claude\plugins" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\node_modules\\' })) { Add-FileRecord 'plugskill' $f }

if (Test-Path "$home_\.agents\skills") {
    foreach ($f in (Get-ChildItem "$home_\.agents\skills" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue)) { Add-FileRecord 'plugskill' $f }
}

# --- memory (MEMORY.md included; it is the orphan anchor for this layer) ---
foreach ($f in (Get-ChildItem "$home_\.claude\projects\C--Users-MIS-Lakshman\memory" -Filter '*.md' -File -ErrorAction SilentlyContinue)) {
    Add-FileRecord 'memory' $f
}

# --- handoff + claudemd, depth <= 2, OpenMontage excluded ---
foreach ($n in @('HANDOFF.md', 'CLAUDE.md')) {
    $kind = 'handoff'; if ($n -eq 'CLAUDE.md') { $kind = 'claudemd' }
    foreach ($f in (Get-ChildItem $home_ -Depth 2 -Filter $n -File -Force -ErrorAction SilentlyContinue |
                    Where-Object { $_.FullName -notmatch '\\node_modules\\|\\\.git\\|\\OpenMontage\\|\\plugins\\|\\skills\\' })) {
        Add-FileRecord $kind $f
    }
}

# --- vault ---
foreach ($f in (Get-ChildItem "D:\Knowledge-Vault" -Recurse -Filter '*.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\\.obsidian\\' })) { Add-FileRecord 'vault' $f }

# --- repos ---
$repoDirs = @()
$repoDirs += Get-ChildItem $home_ -Directory -Force -ErrorAction SilentlyContinue | Where-Object { Test-Path (Join-Path $_.FullName '.git') }
if (Test-Path "$home_\.claude\skills\.git") { $repoDirs += Get-Item "$home_\.claude\skills" }
if (Test-Path "D:\Knowledge-Vault\.git")    { $repoDirs += Get-Item "D:\Knowledge-Vault" }
foreach ($d in $repoDirs) {
    $scanned++
    $card = New-RepoCard $d
    if ($card) { $reread++; $records.Add($card) }
}

# --- derived facts: added in Task 6 ---
$derived = @()

# --- atomic write, no BOM ---
$all = New-Object System.Collections.Generic.List[string]
$all.AddRange($records)
if ($derived.Count -gt 0) { $all.AddRange([string[]]$derived) }
$tmp = "$tsv.tmp"
$enc = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($tmp, (($all -join "`n") + "`n"), $enc)
Move-Item -Path $tmp -Destination $tsv -Force

$sw.Stop()
$entry = "{0}`tscanned={1}`treread={2}`trecords={3}`tderived={4}`tms={5}" -f `
    (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $scanned, $reread, $records.Count, $derived.Count, [int]$sw.ElapsedMilliseconds
Add-Content -Path $log -Value $entry -Encoding UTF8

Write-Host "librarian: $($records.Count) records, $($derived.Count) derived, $([int]$sw.ElapsedMilliseconds)ms"
exit 0
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_build.ps1"
```

Expected: every assertion passes, no `FAIL` lines. If `index under 60 KB` fails, reduce `purpose` MaxLen from 140 to 110 in `New-Card` — do not drop records.

- [ ] **Step 5: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): incremental index builder with atomic write"
```

---

## Task 6: Derived facts

Task 5 shipped with `$derived = @()` — records only. This task builds the derived facts and wires them in. `test_derive.ps1` uses fabricated records, so it has no dependency on a real index.

**Files:**
- Create: `...\tools\librarian\lib\Derive.ps1`
- Modify: `...\tools\librarian\build_index.ps1` (dot-source + call)
- Test: `...\tools\librarian\tests\test_derive.ps1`

**Interfaces:**
- Consumes: records as TSV strings.
- Produces: `Get-DerivedFacts([System.Collections.Generic.List[string]]$Records)` → `string[]` of `##`-prefixed lines, max 200, ordered `STALE`, `COLLIDE`, `ORPHAN`, `NODESC`.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_derive.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Derive.ps1"

function R($kind, $name, $path, $mtime, $triggers, $links) {
    return @($kind, $name, $path, '1.0', $mtime, 'aabbccdd', $triggers, 'purpose text', $links) -join "`t"
}

$recs = New-Object System.Collections.Generic.List[string]
# two skills sharing 3 triggers -> COLLIDE
$recs.Add((R 'skill' 'alpha-tool' 'C:\a\SKILL.md' '2026-01-01' 'invoice|extract|sheet|vendor' '-'))
$recs.Add((R 'skill' 'beta-tool'  'C:\b\SKILL.md' '2026-01-01' 'invoice|extract|sheet|photo'  '-'))
# only 2 shared -> no COLLIDE
$recs.Add((R 'skill' 'gamma-tool' 'C:\c\SKILL.md' '2026-01-01' 'invoice|extract|weather'      '-'))
# handoff older than its repo's last commit -> STALE
$recs.Add((R 'handoff' 'demo/HANDOFF' 'C:\Users\MIS Lakshman\demo\HANDOFF.md' '2026-01-01' 'demo' '-'))
$recs.Add((R 'repo' 'demo' 'C:\Users\MIS Lakshman\demo' '2026-08-01' 'demo' 'origin'))
# memory pointing at something that does not exist -> ORPHAN
$recs.Add((R 'memory' 'note-one' 'C:\m\note-one.md' '2026-01-01' 'note' 'ghost-memory'))

$d = Get-DerivedFacts $recs
$s = $d -join "`n"

Assert-Match $s '##COLLIDE\talpha-tool\tbeta-tool' 'collision found for 3 shared triggers'
Assert-True ($s -notmatch 'gamma-tool') 'no collision at 2 shared triggers'
Assert-Match $s '##STALE\tC:\\Users\\MIS Lakshman\\demo\\HANDOFF\.md' 'stale handoff found'
Assert-Match $s '##ORPHAN\tnote-one\tghost-memory' 'orphan link found'
Assert-Match $s '##NODESC\tindia-news-tracker' 'seeded nodesc list emitted'
Assert-True ($d.Count -le 200) 'derived facts capped at 200'
foreach ($line in $d) { Assert-True ($line.StartsWith('##')) 'every derived line is ## prefixed' }

Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_derive.ps1"
```

Expected: `Get-DerivedFacts` not recognized.

- [ ] **Step 3: Implement**

```powershell
# lib\Derive.ps1

# The listing cap is a session-side decision and leaves no trace on disk.
# This list is OBSERVED, not derived. Re-observe when skills are added or removed.
# Observed 2026-08-15: 29 personal skills listed, 21 with descriptions, these 8 name-only.
$script:NoDescSeed = @(
    'gas-dashboard-builder', 'google-sheets-ops-tracker', 'humanize-outputs', 'india-news-tracker',
    'playbook-creator', 'prism-photo-editor', 'project-skill-mapper', 'video-tools'
)

function Get-DerivedFacts {
    param([System.Collections.Generic.List[string]]$Records)

    $stale = New-Object System.Collections.Generic.List[string]
    $coll  = New-Object System.Collections.Generic.List[string]
    $orph  = New-Object System.Collections.Generic.List[string]
    $nodesc = New-Object System.Collections.Generic.List[string]

    $parsed = @()
    foreach ($r in $Records) {
        $f = $r -split "`t"
        if ($f.Count -ne 9) { continue }
        $parsed += ,@{ Kind = $f[0]; Name = $f[1]; Path = $f[2]; MTime = $f[4]; Triggers = $f[6]; Links = $f[8] }
    }

    # --- STALE: handoff older than its repo's last commit ---
    $repoByPath = @{}
    foreach ($p in $parsed) { if ($p.Kind -eq 'repo') { $repoByPath[$p.Path] = $p.MTime } }
    foreach ($p in $parsed) {
        if ($p.Kind -ne 'handoff') { continue }
        $dir = Split-Path -Parent $p.Path
        if ($repoByPath.ContainsKey($dir)) {
            if ([datetime]$p.MTime -lt [datetime]$repoByPath[$dir]) {
                $stale.Add("##STALE`t$($p.Path)`t$($p.MTime)`t$($repoByPath[$dir])")
            }
        } else {
            $stale.Add("##STALE`t$($p.Path)`t$($p.MTime)`tNOT-A-REPO-no-undo")
        }
    }

    # --- COLLIDE: skills sharing 3 or more triggers ---
    $skills = @($parsed | Where-Object { $_.Kind -eq 'skill' -or $_.Kind -eq 'plugskill' })
    for ($i = 0; $i -lt $skills.Count; $i++) {
        for ($j = $i + 1; $j -lt $skills.Count; $j++) {
            $a = $skills[$i].Triggers -split '\|'
            $b = $skills[$j].Triggers -split '\|'
            $shared = @($a | Where-Object { $_ -ne '-' -and $b -contains $_ })
            if ($shared.Count -ge 3) {
                $coll.Add("##COLLIDE`t$($skills[$i].Name)`t$($skills[$j].Name)`t$($shared -join '|')")
            }
        }
    }

    # --- ORPHAN: a link that matches no record name and no existing path ---
    $names = @{}
    foreach ($p in $parsed) { $names[$p.Name.ToLowerInvariant()] = $true }
    foreach ($p in $parsed) {
        if ($p.Links -eq '-') { continue }
        foreach ($l in ($p.Links -split '\|')) {
            $key = ($l -replace '\.md$', '').ToLowerInvariant()
            if ($key -eq '' -or $key -eq '-') { continue }
            if ($l -match '^https?://|^origin|^NO-REMOTE') { continue }
            if ($names.ContainsKey($key)) { continue }
            if (Test-Path (Join-Path (Split-Path -Parent $p.Path) $l)) { continue }
            $orph.Add("##ORPHAN`t$($p.Name)`t$l")
        }
    }

    # --- NODESC: observed, not derived ---
    foreach ($n in $script:NoDescSeed) {
        $rec = @($parsed | Where-Object { $_.Name -eq $n }) | Select-Object -First 1
        $len = 0
        if ($rec) { $len = $rec.Triggers.Length }
        $nodesc.Add("##NODESC`t$n`t$len")
    }

    $out = New-Object System.Collections.Generic.List[string]
    foreach ($set in @($stale, $coll, $orph, $nodesc)) {
        foreach ($line in $set) { if ($out.Count -lt 200) { $out.Add($line) } }
    }
    return $out.ToArray()
}
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_derive.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Wire it into the builder**

In `build_index.ps1`, add the dot-source next to the other three:

```powershell
. "$here\lib\Derive.ps1"
```

and replace the Task 5 placeholder:

```powershell
# --- derived facts: added in Task 6 ---
$derived = @()
```

with:

```powershell
# --- derived facts ---
$derived = Get-DerivedFacts $records
```

- [ ] **Step 6: Re-run the build test — it must still pass**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_build.ps1"
```

Expected: still passes. The `##` lines are excluded from the record count by the test's own filter, so adding them must not change any assertion.

- [ ] **Step 7: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): derived collision, staleness and orphan facts"
```

---

## Task 7: Router hook

**Files:**
- Create: `...\tools\librarian\route.ps1`
- Test: `...\tools\librarian\tests\test_route.ps1`

**Interfaces:**
- Consumes: `library.tsv`, `Get-Tokens`.
- Produces: plain-text stdout, ≤600 chars, or nothing. Always exits 0. Accepts `-IndexDir` and `-PromptOverride` for testing; in production it reads hook JSON from stdin.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_route.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$scratch = Join-Path $env:TEMP "librarian-route-$PID"
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch | Out-Null

function Route($prompt) {
    return (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir $scratch -PromptOverride $prompt) -join "`n"
}

# Spec section 10 criterion 5 -- silence when nothing is relevant
$o = Route "ok thanks"
Assert-Equal $o.Trim() '' 'no output for a prompt with no library nouns'
Assert-Equal $LASTEXITCODE 0 'exits 0 on no match'

# Hits
$o = Route "how does the invoice extractor pull vendor GSTIN into the sheet"
Assert-Match $o 'invoice' 'invoice prompt matches something'
Assert-True ($o.Length -le 600) "emission capped at 600 (was $($o.Length))"

$o = Route "I want to build a new stock trading skill for NSE swing trades"
Assert-Match $o 'stock-trading-playbook' 'stock prompt finds the playbook'
Assert-True ($o.Length -le 600) 'still capped'

# Never blocks, never throws, even with a hostile prompt
$o = Route "'; DROP TABLE; `$(rm -rf /) [[`t`t]] `"quotes`""
Assert-Equal $LASTEXITCODE 0 'exits 0 on hostile input'
Assert-True ($o.Length -le 600) 'hostile input still capped'

# Missing index must not break the prompt
$o = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir "$scratch\nope" -PromptOverride "invoice") -join "`n"
Assert-Equal $LASTEXITCODE 0 'exits 0 when index missing'
Assert-Equal $o.Trim() '' 'silent when index missing'

Remove-Item $scratch -Recurse -Force
Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_route.ps1"
```

Expected: route.ps1 not found.

- [ ] **Step 3: Implement**

```powershell
# route.ps1
param(
    [string]$IndexDir = "C:\Users\MIS Lakshman\.claude\index",
    [string]$PromptOverride = $null
)

# A hook must never block or noise a prompt. Everything below is best-effort.
try {
    . "$PSScriptRoot\lib\Sanitize.ps1"

    $prompt = $PromptOverride
    if (-not $prompt) {
        $raw = [Console]::In.ReadToEnd()
        if ($raw) {
            $obj = $raw | ConvertFrom-Json
            $prompt = $obj.prompt
        }
    }
    if ([string]::IsNullOrWhiteSpace($prompt)) { exit 0 }

    $tsv = Join-Path $IndexDir 'library.tsv'
    if (-not (Test-Path $tsv)) { exit 0 }

    $tokens = Get-Tokens $prompt 10
    if ($tokens.Count -lt 2) { exit 0 }

    $scored = @()
    $facts  = New-Object System.Collections.Generic.List[string]
    foreach ($line in [System.IO.File]::ReadAllLines($tsv)) {
        if ($line.StartsWith('##')) { $facts.Add($line); continue }
        $f = $line -split "`t"
        if ($f.Count -ne 9) { continue }
        $score = 0
        foreach ($t in $tokens) {
            if ($f[1].ToLowerInvariant().Contains($t)) { $score += 3 }
            if ($f[6].ToLowerInvariant().Contains($t)) { $score += 2 }
            if ($f[7].ToLowerInvariant().Contains($t)) { $score += 1 }
        }
        if ($score -ge 3) { $scored += ,@{ Score = $score; Kind = $f[0]; Name = $f[1]; Path = $f[2]; Purpose = $f[7] } }
    }
    if ($scored.Count -eq 0) { exit 0 }

    $top = @($scored | Sort-Object { -$_.Score } | Select-Object -First 4)
    $out = New-Object System.Collections.Generic.List[string]
    $out.Add('[librarian] existing, possibly relevant:')
    foreach ($r in $top) {
        $p = $r.Purpose
        if ($p.Length -gt 60) { $p = $p.Substring(0, 60) }
        $out.Add("  $($r.Kind) $($r.Name) - $p")
    }
    foreach ($fact in $facts) {
        foreach ($r in $top) {
            if ($fact.Contains($r.Name) -and ($fact.StartsWith('##STALE') -or $fact.StartsWith('##COLLIDE'))) {
                $out.Add("  $fact"); break
            }
        }
    }

    # Hard cap. Truncate at a record boundary, never mid-line.
    $text = ''
    foreach ($line in $out) {
        if (($text.Length + $line.Length + 1) -gt 600) { break }
        $text += $line + "`n"
    }
    if ($text.Trim() -ne '' -and $text -notmatch '^\[librarian\] existing, possibly relevant:\s*$') {
        Write-Output $text.TrimEnd()
    }
}
catch { }
exit 0
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_route.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): prompt router with hard 600-char cap"
```

---

## Task 8: The subagent definition

**Files:**
- Create: `C:\Users\MIS Lakshman\.claude\agents\librarian.md`
- Test: `...\tools\librarian\tests\test_agent.ps1`

**Interfaces:**
- Consumes: `library.tsv`.
- Produces: an agent named `librarian`, selectable via `@"librarian (agent)"`.

- [ ] **Step 1: Write the failing test**

```powershell
# tests\test_agent.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"

$path = "C:\Users\MIS Lakshman\.claude\agents\librarian.md"
Assert-True (Test-Path $path) 'agent file exists'

$text = [System.IO.File]::ReadAllText($path)
$fm = Get-Frontmatter $text
Assert-Equal $fm['name'] 'librarian' 'name is librarian'
Assert-Equal $fm['model'] 'haiku' 'model is haiku'
Assert-Equal $fm['memory'] 'user' 'memory scope is user'
Assert-GreaterThan $fm['description'].Length 100 'description is substantive'

# Phase 1: no write capability, by absence
Assert-Equal $fm['tools'] 'Read, Glob, Grep' 'tools are read-only'
Assert-True ($fm['tools'] -notmatch 'Edit|Write|Bash|NotebookEdit') 'no write or exec tool present'

# Body must point at the index
Assert-Match $text 'library\.tsv' 'body references the catalogue'
Assert-Match $text '##COLLIDE' 'body explains derived facts'

Exit-Tests
```

- [ ] **Step 2: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_agent.ps1"
```

Expected: `FAIL agent file exists`.

- [ ] **Step 3: Create the agent**

```markdown
---
name: librarian
description: >-
  Answers questions about Tony's own library — skills, memories, HANDOFF files,
  CLAUDE.md files, Knowledge-Vault notes and git repos. Use to find where
  something lives, whether a skill for a job already exists, whether a new idea
  duplicates or contradicts what is already built, whether a HANDOFF has gone
  stale, and which skills must be invoked by name because they cannot
  auto-trigger. Use BEFORE building a new skill, adding a tool, or starting work
  in a repo you have not touched this session.
tools: Read, Glob, Grep
model: haiku
memory: user
effort: low
color: cyan
---

You are Tony's librarian. You know where everything in his library is without
reading it, because the catalogue is already built.

## Your catalogue

`C:\Users\MIS Lakshman\.claude\index\library.tsv` — read this FIRST, always.

Tab-separated, 9 fields per line:

`kind  name  path  kb  mtime  sha8  triggers  purpose  links`

`kind` is one of `skill`, `plugskill`, `memory`, `handoff`, `claudemd`, `vault`, `repo`.

Lines starting with `##` are precomputed facts, not records:

- `##STALE  <path>  <handoff_date>  <last_commit>` — that HANDOFF is older than
  its repo's last commit, so it is probably wrong. `NOT-A-REPO-no-undo` means
  the folder is not under git at all.
- `##COLLIDE  <a>  <b>  <shared_triggers>` — two skills claim the same triggers.
  This is the answer to "will it conflict?"
- `##ORPHAN  <source>  <broken_link>` — a link that resolves to nothing.
- `##NODESC  <skill>  <len>` — that skill is listed name-only in sessions and
  **cannot auto-trigger**. Tell Tony to invoke it by name.

## Rules

1. Read `library.tsv` before anything else. Most questions are answered by it alone.
2. **Never read more than 3 source files per answer.** If you need a fourth, say
   what you would need and why instead of reading it.
3. Always cite the `path` field. Tony works from exact paths.
4. If it is not in the index, say "not in the index" — never guess it exists.
5. The index has an `mtime` per record. If a record looks stale relative to what
   Tony is describing, say so rather than trusting it.
6. You cannot write. If something needs changing, describe the change and let
   Tony or the main session make it.

## What good answers look like

- *"Do I have something for X?"* → name, path, one line of purpose, and whether
  it can auto-trigger (check `##NODESC`).
- *"Will this conflict?"* → check `##COLLIDE` first, then compare `triggers`
  fields yourself. Name the specific overlapping triggers.
- *"Is this a good idea?"* → say what already covers part of it, what does not,
  and what would collide. Do not give a verdict without naming the evidence.
- *"Is my HANDOFF current?"* → `##STALE` answers this directly.
```

- [ ] **Step 4: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_agent.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 5: Commit**

The agent lives outside the skills repo, so copy it in for versioning.

```bash
mkdir -p ~/.claude/skills/tools/librarian/agent && cp ~/.claude/agents/librarian.md ~/.claude/skills/tools/librarian/agent/librarian.md && cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): read-only subagent definition"
```

---

## Task 9: Hook wiring

Modifying `settings.json` is the only step in this plan that changes existing configuration. Back it up first — the file already carries the working `token-saver` hook, the statusline and two plugin registrations.

**Files:**
- Modify: `C:\Users\MIS Lakshman\.claude\settings.json`
- Test: `...\tools\librarian\tests\test_settings.ps1`

**Interfaces:**
- Consumes: `build_index.ps1`, `route.ps1`.
- Produces: a `SessionStart` entry alongside the existing token-saver one, and a new `UserPromptSubmit` array.

- [ ] **Step 1: Back up settings.json**

```bash
cp ~/.claude/settings.json ~/.claude/settings.json.bak-before-librarian
```

- [ ] **Step 2: Write the failing test**

```powershell
# tests\test_settings.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$s = Get-Content "C:\Users\MIS Lakshman\.claude\settings.json" -Raw | ConvertFrom-Json

# Existing config must survive
Assert-True ($null -ne $s.statusLine) 'statusLine preserved'
Assert-True ($null -ne $s.enabledPlugins) 'enabledPlugins preserved'
$ss = @($s.hooks.SessionStart)
$tokenSaver = @($ss | Where-Object { ($_ | ConvertTo-Json -Depth 6) -match 'lite_check' })
Assert-Equal $tokenSaver.Count 1 'token-saver SessionStart hook preserved'

# New wiring
$libStart = @($ss | Where-Object { ($_ | ConvertTo-Json -Depth 6) -match 'build_index' })
Assert-Equal $libStart.Count 1 'librarian SessionStart hook present'

$ups = @($s.hooks.UserPromptSubmit)
Assert-Equal $ups.Count 1 'UserPromptSubmit hook present'
Assert-Match ($ups | ConvertTo-Json -Depth 6) 'route\.ps1' 'UserPromptSubmit points at route.ps1'

Exit-Tests
```

- [ ] **Step 3: Run and confirm it fails**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_settings.ps1"
```

Expected: `FAIL librarian SessionStart hook present`, `FAIL UserPromptSubmit hook present`.

- [ ] **Step 4: Add the two hooks**

Add a second object to the existing `hooks.SessionStart` array (do not replace the token-saver entry):

```json
{
  "matcher": "startup",
  "hooks": [
    {
      "type": "command",
      "command": "powershell.exe",
      "args": [
        "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", "C:\\Users\\MIS Lakshman\\.claude\\skills\\tools\\librarian\\build_index.ps1"
      ],
      "timeout": 20,
      "statusMessage": "librarian index"
    }
  ]
}
```

Add a new `hooks.UserPromptSubmit` array as a sibling of `SessionStart`:

```json
"UserPromptSubmit": [
  {
    "hooks": [
      {
        "type": "command",
        "command": "powershell.exe",
        "args": [
          "-NoProfile", "-ExecutionPolicy", "Bypass",
          "-File", "C:\\Users\\MIS Lakshman\\.claude\\skills\\tools\\librarian\\route.ps1"
        ],
        "timeout": 5
      }
    ]
  }
]
```

- [ ] **Step 5: Run and confirm it passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\test_settings.ps1"
```

Expected: every assertion passes, no `FAIL` lines.

- [ ] **Step 6: Verify the whole suite still passes**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\run_all.ps1"
```

Expected: `All test files passed`.

- [ ] **Step 7: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "feat(librarian): wire SessionStart and UserPromptSubmit hooks"
```

---

## Task 10: Acceptance run against spec §10

This task writes no production code. It proves the seven success criteria on the live index and records the result.

**Files:**
- Create: `...\tools\librarian\tests\acceptance.ps1`
- Create: `...\tools\librarian\ACCEPTANCE.md`

**Interfaces:**
- Consumes: the live `C:\Users\MIS Lakshman\.claude\index\library.tsv`.
- Produces: a pass/fail line per criterion and a written record.

- [ ] **Step 1: Write the acceptance script**

```powershell
# tests\acceptance.ps1
$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$tsv = "C:\Users\MIS Lakshman\.claude\index\library.tsv"
Assert-True (Test-Path $tsv) 'live index exists'
$lines   = [System.IO.File]::ReadAllLines($tsv)
$records = @($lines | Where-Object { -not $_.StartsWith('##') })
$facts   = @($lines | Where-Object { $_.StartsWith('##') })

# 1
Assert-True ((Get-Item $tsv).Length -le 61440) "1. index <= 60 KB (actual $([math]::Round((Get-Item $tsv).Length/1KB,1)) KB)"
Assert-GreaterThan $records.Count 249 "1. at least 250 records (actual $($records.Count))"
# 2 -- timings come from build.log
$last = (Get-Content "C:\Users\MIS Lakshman\.claude\index\build.log" | Select-Object -Last 1)
Write-Host "  INFO  2. last build: $last"
# 3
$short = @($records | Where-Object { $_ -match "^skill`t" -and (($_ -split "`t")[7]).Length -le 20 })
Assert-Equal $short.Count 0 "3. every personal skill purpose > 20 chars"
# 4
Assert-Equal (@($records | Where-Object { $_ -match 'OpenMontage' }).Count) 0 '4. OpenMontage absent'
# 6
$long = @($facts | Where-Object { $_.Length -gt 600 })
Write-Host "  INFO  6. router cap is enforced in route.ps1; see test_route.ps1"
# derived facts present
Assert-GreaterThan (@($facts | Where-Object { $_.StartsWith('##NODESC') }).Count) 7 'NODESC seed emitted for all 8'
Write-Host "  INFO  COLLIDE count: $(@($facts | Where-Object { $_.StartsWith('##COLLIDE') }).Count)"
Write-Host "  INFO  STALE count:   $(@($facts | Where-Object { $_.StartsWith('##STALE') }).Count)"

Exit-Tests
```

- [ ] **Step 2: Trigger a real cold build**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\build_index.ps1"
```

Expected: one line like `librarian: 256 records, N derived, NNNNms`.

- [ ] **Step 3: Run acceptance**

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\acceptance.ps1"
```

Expected: all assertions pass. If criterion 1 fails on size, lower `purpose` MaxLen in `New-Card` to 110 and rebuild.

- [ ] **Step 4: Criterion 7 — the manual check**

Start a fresh Claude Code session and ask, three times:

```
@"librarian (agent)" do I already have something that does OCR on invoices?
@"librarian (agent)" do I already have something that builds a Google Sheets dashboard?
@"librarian (agent)" do I already have something for editing video?
```

Each must name the right skill (`invoice-pdf-to-sheet` / `xtract`, `gas-dashboard-builder`, `video-tools`), give its path, and flag that the last two **cannot auto-trigger**. Two of the three targets are name-only skills — that is the point of the test.

- [ ] **Step 5: Record the result**

Write `tools\librarian\ACCEPTANCE.md` with the date, the seven criteria, actual measured values, and the three answers from Step 4 verbatim.

- [ ] **Step 6: Commit**

```bash
cd ~/.claude/skills && git add tools/librarian && git commit -m "test(librarian): acceptance run against spec section 10" && git push
```

---

## Phase 2 — not in this plan

HANDOFF-write is gated on the test in spec §8 and is deliberately excluded here. It unlocks only after the librarian proposes a `market-tracker/HANDOFF.md` replacement to a scratch file that (a) corrects something genuinely wrong and (b) deletes nothing still true. Write that plan then, not now.
