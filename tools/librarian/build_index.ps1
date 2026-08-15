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
#   5 -> third-party skills dropped entirely; library is Tony's own work only
#   6 -> tokenizer: 'plan'/'today'/'tomorrow'/'yesterday' added to stopwords.
#        MUST bump -- reuse is keyed on source mtime and no source file changes
#        when the stopword list does, so reused cards would keep stale triggers.
#   7 -> repo purpose falls back README -> HANDOFF.md -> CLAUDE.md. Repo cards
#        are reused on an unchanged HEAD sha, so without this bump the 10
#        blank-purpose repos would stay blank until each one next committed.
#   8 -> Get-FirstProse skips navigational boilerplate ("Pick-up file for a
#        fresh Claude session"), which 5 of 9 handoffs shared byte-for-byte.
#        No source file changes when the pattern list does -- must bump.
#   9 -> Get-FirstProse works on PARAGRAPHS, not physical lines. Rejecting line
#        1 of a hard-wrapped boilerplate paragraph returned line 2, producing
#        purposes that were sentence fragments ("chat history, because another
#        account will not have either"). Bumped after being caught by 7 above:
#        editing Cards.ps1 alone reuses every card and shows no change at all.
#  10 -> reject "**Label:**" metadata blocks as purposes. Fixing the sentence
#        fragments exposed the layer underneath: 5 handoffs then all reported
#        "**Owner:** Tony Chamling (non-coder...)".
$SchemaVersion = 10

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

# --- plugin skills: DELIBERATELY NOT INDEXED (2026-08-15, Tony's call) ---
#
# The library is Tony's own work only. Third-party skills are excluded whether
# they are free or paid: everything under `.claude\plugins` (superpowers,
# anthropic-skills, whatsapp, figma, twilio, brightdata, slack, zapier,
# searchfit-seo, ...) and everything under `.agents\skills` (the paid muapi
# set, which has no API key on this machine and cannot run anyway).
#
# Rationale: the librarian answers "do I already have this", "will this
# conflict", "is this stale". None of those are actionable against a vendor's
# files -- he cannot fix superpowers' template placeholders or muapi's missing
# reference docs. Indexing them cost 27 records and produced only noise: both
# surviving ##COLLIDE facts were plugin-internal, and 9 of the 25 orphans that
# survived the resolution fixes were third-party dead links.
#
# If ever re-enabled, the hard-won bit was version dedup: plugin caches keep
# every installed version side by side (superpowers 6.1.1, 6.2.0 AND 6.3.0 were
# all on disk). Indexing all of them added 36 junk records and manufactured 46
# of 50 false collisions -- a skill "conflicting" with its own older copy. Key
# on marketplace+name, prefer `cache\` over `marketplaces\`, then highest
# version. See git history for the removed implementation.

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
