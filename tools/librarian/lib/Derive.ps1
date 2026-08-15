# Precomputes the facts Tony actually asks for, so the librarian can answer
# "will this conflict?" and "is this stale?" without reading a single source file.
#
# Emits '##'-prefixed lines appended after the records in library.tsv.

# The session listing cap leaves NO trace on disk -- it is decided per session
# and cannot be derived from any file. This list is OBSERVED, not computed, and
# it moves between two sessions on the SAME day (8 -> 19 on 2026-08-15, with no
# skill added or removed). Source of truth is data\nodesc.txt; this file only
# loads it and reports its age. The indexer must never claim to have derived it.
$script:NoDescObserved = ''
$script:NoDescSeed = @()

$__nodescFile = Join-Path $PSScriptRoot '..\data\nodesc.txt'
if (Test-Path $__nodescFile) {
    $__inBody = $false
    foreach ($__line in (Get-Content $__nodescFile -Encoding UTF8)) {
        $__t = $__line.Trim()
        if ($__t -eq '---') { $__inBody = $true; continue }
        if ($__t -eq '' -or $__t.StartsWith('#')) { continue }
        if ($__inBody) { $script:NoDescSeed += $__t }
        elseif ($__t -match '^observed:\s*(\S+)') { $script:NoDescObserved = $matches[1] }
    }
}

# A missing or garbled data file must never break the SessionStart hook.
if ($script:NoDescSeed.Count -eq 0) {
    $script:NoDescSeed = @(
        'gas-dashboard-builder', 'google-sheets-ops-tracker', 'humanize-outputs', 'india-news-tracker',
        'playbook-creator', 'prism-photo-editor', 'project-skill-mapper', 'video-tools'
    )
}

# Every .md filename in the library, lowercased, for resolving links that are
# relative to their SUBJECT rather than to the source file. build_index.ps1's own
# six walks are all -Filter'd to SKILL.md / memory / vault, so none of them ever
# sees a skill's reference\*.md -- exactly the class that produced 34 of the 80
# false orphans. Memoized: tests call Get-DerivedFacts repeatedly.
$script:LibraryFilenames = $null
function Get-LibraryFilenames {
    if ($null -ne $script:LibraryFilenames) { return $script:LibraryFilenames }

    $set = @{}
    $h = $env:USERPROFILE
    $roots = @("$h\.claude\skills", "$h\.claude\projects\C--Users-MIS-Lakshman\memory",
               'D:\Knowledge-Vault', 'D:\Claude-Migration')
    foreach ($d in (Get-ChildItem $h -Directory -Force -ErrorAction SilentlyContinue)) {
        if ($d.Name -eq 'OpenMontage' -or $d.Name -eq 'AppData') { continue }
        if (Test-Path (Join-Path $d.FullName '.git')) { $roots += $d.FullName }
    }
    foreach ($r in $roots) {
        if (-not (Test-Path $r)) { continue }
        foreach ($f in (Get-ChildItem $r -Recurse -File -Filter '*.md' -ErrorAction SilentlyContinue)) {
            if ($f.FullName -match '\\(\.git|\.obsidian|node_modules|_backups|OpenMontage)\\') { continue }
            $set[$f.Name.ToLowerInvariant()] = $true
        }
    }
    $script:LibraryFilenames = $set
    return $set
}

function Get-DerivedFacts {
    param($Records)

    $stale  = New-Object System.Collections.Generic.List[string]
    $coll   = New-Object System.Collections.Generic.List[string]
    $orph   = New-Object System.Collections.Generic.List[string]
    $nodesc = New-Object System.Collections.Generic.List[string]
    $todo   = New-Object System.Collections.Generic.List[string]

    $parsed = New-Object System.Collections.Generic.List[hashtable]
    foreach ($r in $Records) {
        $f = $r -split "`t"
        if ($f.Count -ne 9) { continue }
        $parsed.Add(@{ Kind = $f[0]; Name = $f[1]; Path = $f[2]; MTime = $f[4]; Triggers = $f[6]; Links = $f[8] })
    }

    # --- STALE: a HANDOFF older than its repo's last commit is probably wrong ---
    $repoByPath = @{}
    foreach ($p in $parsed) { if ($p.Kind -eq 'repo') { $repoByPath[$p.Path] = $p.MTime } }

    foreach ($p in $parsed) {
        if ($p.Kind -ne 'handoff') { continue }
        $dir = Split-Path -Parent $p.Path
        if ($repoByPath.ContainsKey($dir)) {
            # Must be typed before use: [ref] to an untyped $null cannot resolve
            # the TryParse overload on PowerShell 5.1.
            $handoffDate = [datetime]::MinValue
            $commitDate  = [datetime]::MinValue
            if ([datetime]::TryParse($p.MTime, [ref]$handoffDate) -and [datetime]::TryParse($repoByPath[$dir], [ref]$commitDate)) {
                if ($handoffDate -lt $commitDate) {
                    $stale.Add("##STALE`t$($p.Path)`t$($p.MTime)`t$($repoByPath[$dir])")
                }
            }
        } else {
            # A HANDOFF in a folder that is not a git repo: no undo, no backup.
            $stale.Add("##STALE`t$($p.Path)`t$($p.MTime)`tNOT-A-REPO-no-undo")
        }
    }

    # --- COLLIDE: skills claiming 3 or more of the same triggers ---
    $skills = New-Object System.Collections.Generic.List[hashtable]
    foreach ($p in $parsed) { if ($p.Kind -eq 'skill' -or $p.Kind -eq 'plugskill') { $skills.Add($p) } }

    for ($i = 0; $i -lt $skills.Count; $i++) {
        $a = $skills[$i].Triggers -split '\|'
        for ($j = $i + 1; $j -lt $skills.Count; $j++) {
            # Same name = the same skill from two paths, not a conflict.
            # Defensive: the builder already keeps only the newest cached version.
            if ($skills[$i].Name -eq $skills[$j].Name) { continue }
            $b = $skills[$j].Triggers -split '\|'
            $shared = New-Object System.Collections.Generic.List[string]
            foreach ($t in $a) {
                if ($t -eq '-' -or $t -eq '') { continue }
                if ($b -contains $t) { $shared.Add($t) }
            }
            if ($shared.Count -ge 3) {
                $coll.Add("##COLLIDE`t$($skills[$i].Name)`t$($skills[$j].Name)`t$($shared -join '|')")
            }
        }
    }

    # --- ORPHAN: a link resolving to no record, no sibling, and no file anywhere
    #
    # Three bugs made this 96% false (80 flagged, 3 actionable) before the fix:
    #   1. repo cards store a DIRECTORY in Path, every other kind stores a FILE.
    #      A blanket Split-Path -Parent probed one level too high, so all 25
    #      repo links were flagged -- links Cards.ps1 only records after
    #      Test-Path already proved they exist.
    #   2. links are relative to the SUBJECT, not the source file. A memory
    #      about a skill says 'reference/foo.md', meaning the skill's dir.
    #      34 such targets existed on disk and were still flagged.
    #   3. prose was reaching the links field at all -- fixed in Cards.ps1.
    $names = @{}
    foreach ($p in $parsed) { $names[$p.Name.ToLowerInvariant()] = $true }

    $seenFiles = Get-LibraryFilenames

    # Kinds whose dead links Tony cannot act on:
    #   plugskill - third-party plugin internals. superpowers' 'N-brief.md' is a
    #               template placeholder, muapi's ICP.md ships absent. Not his
    #               files, not his fix.
    #   vault     - Obsidian note-to-note links (Home.md, Tasks.md, daily notes).
    #               Descoped 2026-08-15 at Tony's request; delete 'vault' from
    #               this list to switch them back on.
    # Together these were 20 of the 25 that survived the resolution fixes.
    $OrphanSkipKinds = @('plugskill', 'vault')

    foreach ($p in $parsed) {
        if ($p.Links -eq '-') { continue }
        if ($OrphanSkipKinds -contains $p.Kind) { continue }
        foreach ($l in ($p.Links -split '\|')) {
            if ($l -eq '' -or $l -eq '-') { continue }
            if ($l -match '^https?://' -or $l -match '^origin' -or $l -eq 'NO-REMOTE') { continue }

            $key = ($l -replace '\.md$', '').ToLowerInvariant()
            if ($names.ContainsKey($key)) { continue }

            # Fix 1: repo Path is a directory; everything else is a file.
            $base = if ($p.Kind -eq 'repo') { $p.Path } else { Split-Path -Parent $p.Path }
            if ($base -and (Test-Path (Join-Path $base $l))) { continue }

            # Fix 2: resolve the basename anywhere in the library before calling
            # it broken. A found file means the path was relative to something
            # else, not that the pointer is dead.
            if ($seenFiles.ContainsKey((Split-Path $l -Leaf).ToLowerInvariant())) { continue }

            # A wikilink slug that matches no record is a FORWARD reference to a
            # memory not yet written. The memory spec calls that intentional, so
            # it is not breakage and must not be counted as one.
            if ($l -notmatch '[\./\\]' -and $p.Kind -eq 'memory') {
                $todo.Add("##TODOLINK`t$($p.Name)`t$l")
                continue
            }

            $orph.Add("##ORPHAN`t$($p.Name)`t$l")
        }
    }

    # --- NODESC: observed, never derived ---
    foreach ($n in $script:NoDescSeed) {
        $len = 0
        foreach ($p in $parsed) {
            if ($p.Name -eq $n) { $len = $p.Triggers.Length; break }
        }
        $nodesc.Add("##NODESC`t$n`t$len")
    }

    # --- SEEDAGE: how old the NODESC observation is, so the librarian can hedge
    #     instead of asserting. Names no skill, so route.ps1's Contains() filter
    #     can never match it -- it costs nothing on the per-prompt hot path.
    #     $obs is pre-typed: [datetime]::TryParse cannot resolve its overload
    #     against an untyped $null [ref] on PS 5.1.
    if ($script:NoDescObserved) {
        $obs = [datetime]::MinValue
        if ([datetime]::TryParse($script:NoDescObserved, [ref]$obs)) {
            # [math]::Floor, not [int] -- [int] ROUNDS in PowerShell, so an
            # observation 40 minutes old reported as "1 day". Truncate.
            $days = [math]::Floor(((Get-Date) - $obs).TotalDays)
            $nodesc.Add("##SEEDAGE`t$days`t$script:NoDescObserved")
        }
    }

    # --- cap at 200, highest severity first ---
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($set in @($stale, $coll, $orph, $nodesc, $todo)) {
        foreach ($line in $set) {
            if ($out.Count -ge 200) { break }
            $out.Add($line)
        }
    }
    return $out.ToArray()
}
