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
. "$here\lib\Derive.ps1"

if (-not (Test-Path $IndexDir)) { New-Item -ItemType Directory -Path $IndexDir -Force | Out-Null }
$tsv = Join-Path $IndexDir 'library.tsv'
$log = Join-Path $IndexDir 'build.log'

# Bump whenever the card FORMAT or the tokenizer changes. Reuse is keyed on
# source mtime, so a tokenizer change is invisible to it -- no source file
# changed, yet every stored `triggers` field is now stale. Without this guard
# the index silently keeps cards built by the old rules forever.
#   1 -> initial
#   2 -> 3-char tokens (acronyms: OCR/GST/PAN/PDF), stemming, wider stopwords
#   3 -> NODESC seed moved to data\nodesc.txt; new ##SEEDAGE fact
#   4 -> orphan resolution fixed (repo base dir, library-wide basename lookup,
#        prose rejected in Get-BodyLinks); forward wikilinks split to ##TODOLINK
$SchemaVersion = 4

# --- load previous index, keyed by path ---
$prev = @{}
if (Test-Path $tsv) {
    $prevLines = [System.IO.File]::ReadAllLines($tsv)
    $prevSchema = 0
    foreach ($line in $prevLines) {
        if ($line.StartsWith('##SCHEMA')) {
            $parts = $line -split "`t"
            if ($parts.Count -ge 2) { $prevSchema = [int]$parts[1] }
            break
        }
    }
    if ($prevSchema -eq $SchemaVersion) {
        foreach ($line in $prevLines) {
            if ($line.StartsWith('##')) { continue }
            $f = $line -split "`t"
            if ($f.Count -eq 9) { $prev[$f[2]] = @{ Line = $line; MTime = $f[4] } }
        }
    } else {
        Write-Host "librarian: schema $prevSchema -> $SchemaVersion, full rebuild"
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
# _backups\ holds dated copies that keep their original `name:` in frontmatter.
# Indexing them produced a phantom second 'token-saver' whose reference files
# do not exist in the backup folder -- 4 false ORPHAN facts.
foreach ($f in (Get-ChildItem "$homeDir\.claude\skills" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\\.git\\|\\docs\\|\\tools\\|\\_backups\\|\\skills-backup\\' })) {
    Add-FileRecord 'skill' $f
}

# --- plugin skills, newest cached version only ---
# Plugin caches keep every installed version side by side (6.1.1, 6.2.0 and
# 6.3.0 all present for superpowers on 2026-08-15). Only the newest is active.
# Indexing all three added 36 junk records and manufactured 46 of 50 false
# COLLIDE facts -- a skill "conflicting" with its own older copy.
$pluginFiles = @(Get-ChildItem "$homeDir\.claude\plugins" -Recurse -Filter 'SKILL.md' -File -ErrorAction SilentlyContinue |
                 Where-Object { $_.FullName -notmatch '\\\.git\\|\\node_modules\\' })

# Key on marketplace + skill name so the same skill is recognised across both
# layouts:
#   plugins\cache\<marketplace>\<plugin>\<version>\skills\<name>\SKILL.md
#   plugins\marketplaces\<marketplace>\skills\<name>\SKILL.md
# Prefer cache (the installed copy) over marketplaces (the source listing),
# then prefer the highest version.
$newest = @{}
foreach ($f in $pluginFiles) {
    $marketplace = 'unknown'
    if ($f.FullName -match '\\plugins\\(?:cache|marketplaces)\\([^\\]+)\\') { $marketplace = $Matches[1] }
    $key = "$marketplace|$($f.Directory.Name)"

    $rank = 0
    if ($f.FullName -match '\\plugins\\cache\\') { $rank = 1 }

    $ver = [version]'0.0.0'
    if ($f.FullName -match '\\cache\\[^\\]+\\[^\\]+\\(\d+(?:\.\d+)+)\\') {
        try { $ver = [version]$Matches[1] } catch { }
    }

    if (-not $newest.ContainsKey($key)) {
        $newest[$key] = @{ File = $f; Ver = $ver; Rank = $rank }
        continue
    }
    $cur = $newest[$key]
    if ($rank -gt $cur.Rank -or ($rank -eq $cur.Rank -and $ver -gt $cur.Ver)) {
        $newest[$key] = @{ File = $f; Ver = $ver; Rank = $rank }
    }
}
foreach ($e in $newest.Values) { Add-FileRecord 'plugskill' $e.File }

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

# --- derived facts ---
$derived = Get-DerivedFacts $records

# --- atomic write, no BOM ---
$all = New-Object System.Collections.Generic.List[string]
$all.AddRange($records)
$all.Add("##SCHEMA`t$SchemaVersion")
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
