# Builds the librarian catalogue.
#
# Invoked from the SessionStart hook. Incremental: a file whose mtime matches
# the previous index is reused verbatim, never re-read or re-hashed.
#
# Writes atomically via a .tmp + Move-Item, so a crashed build never leaves a
# half-written catalogue behind.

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

$homeDir = "C:\Users\MIS Lakshman"
$records = New-Object System.Collections.Generic.List[string]
$scanned = 0
$reread  = 0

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

# --- personal skills (tools\ and docs\ are not skills) ---
foreach ($f in (Get-ChildItem "$homeDir\.claude\skills" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\docs\\|\\tools\\' })) {
    Add-FileRecord 'skill' $f
}

# --- plugin skills ---
foreach ($f in (Get-ChildItem "$homeDir\.claude\plugins" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\node_modules\\' })) {
    Add-FileRecord 'plugskill' $f
}

# --- muapi skills ---
if (Test-Path "$homeDir\.agents\skills") {
    foreach ($f in (Get-ChildItem "$homeDir\.agents\skills" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue)) {
        Add-FileRecord 'plugskill' $f
    }
}

# --- memory (MEMORY.md included: it is the orphan anchor for this layer) ---
foreach ($f in (Get-ChildItem "$homeDir\.claude\projects\C--Users-MIS-Lakshman\memory" -Filter '*.md' -File -ErrorAction SilentlyContinue)) {
    Add-FileRecord 'memory' $f
}

# --- HANDOFF.md and CLAUDE.md, depth <= 2, OpenMontage excluded ---
foreach ($n in @('HANDOFF.md', 'CLAUDE.md')) {
    $kind = 'handoff'
    if ($n -eq 'CLAUDE.md') { $kind = 'claudemd' }
    foreach ($f in (Get-ChildItem $homeDir -Depth 2 -Filter $n -File -Force -ErrorAction SilentlyContinue |
                    Where-Object { $_.FullName -notmatch '\\node_modules\\|\\\.git\\|\\OpenMontage\\|\\plugins\\|\\skills\\' })) {
        Add-FileRecord $kind $f
    }
}

# --- Knowledge-Vault ---
foreach ($f in (Get-ChildItem "D:\Knowledge-Vault" -Recurse -Filter '*.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\\.obsidian\\' })) {
    Add-FileRecord 'vault' $f
}

# --- repos: one card each, never per-file ---
$repoDirs = New-Object System.Collections.Generic.List[System.IO.DirectoryInfo]
foreach ($d in (Get-ChildItem $homeDir -Directory -Force -ErrorAction SilentlyContinue)) {
    if (Test-Path (Join-Path $d.FullName '.git')) { $repoDirs.Add($d) }
}
if (Test-Path "$homeDir\.claude\skills\.git") { $repoDirs.Add((Get-Item "$homeDir\.claude\skills")) }
if (Test-Path "D:\Knowledge-Vault\.git")      { $repoDirs.Add((Get-Item "D:\Knowledge-Vault")) }

foreach ($d in $repoDirs) {
    $scanned++
    if ($script:ExcludedRepos -contains $d.Name) { continue }

    # Reuse the previous card unless HEAD moved. Two file reads instead of two
    # `git` process spawns -- git was 5.5s of a 6.3s warm build before this.
    $sha = Get-RepoHeadSha $d.FullName
    if ($sha -ne '00000000' -and $prev.ContainsKey($d.FullName)) {
        $pf = $prev[$d.FullName].Line -split "`t"
        if ($pf.Count -eq 9 -and $pf[5] -eq $sha) {
            $records.Add($prev[$d.FullName].Line)
            continue
        }
    }

    $reread++
    $card = New-RepoCard $d
    if ($card) { $records.Add($card) }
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
