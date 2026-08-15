# Precomputes the facts Tony actually asks for, so the librarian can answer
# "will this conflict?" and "is this stale?" without reading a single source file.
#
# Emits '##'-prefixed lines appended after the records in library.tsv.

# The session listing cap leaves NO trace on disk -- it is decided per session
# and cannot be derived from any file. This list is OBSERVED, not computed.
# Observed 2026-08-15: 29 personal skills listed, 21 carried a description,
# these 8 were name-only and therefore cannot auto-trigger.
# Re-observe and update when skills are added or removed. The indexer must
# never claim to have derived this.
$script:NoDescSeed = @(
    'gas-dashboard-builder', 'google-sheets-ops-tracker', 'humanize-outputs', 'india-news-tracker',
    'playbook-creator', 'prism-photo-editor', 'project-skill-mapper', 'video-tools'
)

function Get-DerivedFacts {
    param($Records)

    $stale  = New-Object System.Collections.Generic.List[string]
    $coll   = New-Object System.Collections.Generic.List[string]
    $orph   = New-Object System.Collections.Generic.List[string]
    $nodesc = New-Object System.Collections.Generic.List[string]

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

    # --- ORPHAN: a link resolving to no record and no file on disk ---
    $names = @{}
    foreach ($p in $parsed) { $names[$p.Name.ToLowerInvariant()] = $true }

    foreach ($p in $parsed) {
        if ($p.Links -eq '-') { continue }
        foreach ($l in ($p.Links -split '\|')) {
            if ($l -eq '' -or $l -eq '-') { continue }
            if ($l -match '^https?://' -or $l -match '^origin' -or $l -eq 'NO-REMOTE') { continue }
            $key = ($l -replace '\.md$', '').ToLowerInvariant()
            if ($names.ContainsKey($key)) { continue }
            $sibling = Join-Path (Split-Path -Parent $p.Path) $l
            if (Test-Path $sibling) { continue }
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

    # --- cap at 200, highest severity first ---
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($set in @($stale, $coll, $orph, $nodesc)) {
        foreach ($line in $set) {
            if ($out.Count -ge 200) { break }
            $out.Add($line)
        }
    }
    return $out.ToArray()
}
