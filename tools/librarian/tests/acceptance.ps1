# Proves the spec section 10 success criteria against the LIVE index.
# Writes no production code. Run after a real build.

$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$indexDir = "C:\Users\MIS Lakshman\.claude\index"
$tsv = Join-Path $indexDir 'library.tsv'
Assert-True (Test-Path $tsv) 'live index exists'

$lines   = [System.IO.File]::ReadAllLines($tsv)
$records = @($lines | Where-Object { -not $_.StartsWith('##') })
$facts   = @($lines | Where-Object { $_.StartsWith('##') })
$sizeKB  = [math]::Round((Get-Item $tsv).Length / 1KB, 1)

# --- criterion 1: size and record count ---
Assert-True ($sizeKB -le 95) "1a. index <= 95 KB (actual $sizeKB KB)"
# Floor guards against the indexer silently walking nothing, NOT against an
# exact count -- a precise number here is the same trap as the old NODESC 8.
# 180 sits well under the 198 that Tony's own corpus produces (schema 5, after
# third-party skills were dropped) and well above zero.
Assert-GreaterThan $records.Count 179 "1b. at least 180 records (actual $($records.Count))"

# --- criterion 2: build timings, from the log the builder itself wrote ---
$last = (Get-Content (Join-Path $indexDir 'build.log') | Select-Object -Last 1)
$ms = 0
if ($last -match 'ms=(\d+)') { $ms = [int]$Matches[1] }
Assert-True ($ms -lt 20000) "2. last build under 20s (actual $([math]::Round($ms/1000,2))s)"

# --- criterion 3: the block-scalar regression guard ---
$short = @($records | Where-Object { $_.StartsWith("skill`t") -and (($_ -split "`t")[7]).Length -le 20 })
Assert-Equal $short.Count 0 '3. every personal skill has a purpose over 20 chars'

# --- criterion 4: the excluded repo ---
$excluded = 'Open' + 'Montage'
$inside = @($records | Where-Object { (($_ -split "`t")[2]).Contains("\$excluded\") })
Assert-Equal $inside.Count 0 '4. no record has a path inside the excluded repo'

# --- criterion 5 and 6: router silence and cap ---
$quiet = ((& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -PromptOverride "ok thanks") -join "`n")
Assert-Equal $quiet.Trim() '' '5. router silent on a prompt with no library nouns'

$loud = ((& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -PromptOverride "build a new invoice extractor skill for vendor bills") -join "`n")
Assert-True ($loud.Length -le 600) "6. router emission <= 600 chars (actual $($loud.Length))"
Assert-True ($loud.Length -gt 0) '6b. router does emit on a relevant prompt'

# --- TSV integrity across the whole live index ---
$bad = 0
foreach ($r in $records) {
    $f = $r -split "`t"
    if ($f.Count -ne 9) { $bad++; continue }
    foreach ($x in $f) { if ($x.Length -eq 0) { $bad++ } }
}
Assert-Equal $bad 0 '7. every live record has 9 non-empty fields'

# --- no duplicate skill identities ---
$dupes = @($records | Where-Object { $_.StartsWith('skill') } |
           Group-Object { ($_ -split "`t")[1] } | Where-Object { $_.Count -gt 1 })
Assert-Equal $dupes.Count 0 '8. no duplicated skill names'

# --- derived facts present and sane ---
# The NODESC count tracks data\nodesc.txt, never a frozen literal. The session
# listing cap moves between sessions, so hardcoding a number here bakes in a
# fact that goes stale without failing -- which is what happened at 8.
$nodescFile = Join-Path $PSScriptRoot '..\data\nodesc.txt'
$seedCount = 0
if (Test-Path $nodescFile) {
    $inBody = $false
    foreach ($line in (Get-Content $nodescFile -Encoding UTF8)) {
        $t = $line.Trim()
        if ($t -eq '---') { $inBody = $true; continue }
        if ($inBody -and $t -ne '' -and -not $t.StartsWith('#')) { $seedCount++ }
    }
}
Assert-True ($seedCount -gt 0) '9a. data\nodesc.txt exists and has entries'
Assert-Equal (@($facts | Where-Object { $_.StartsWith('##NODESC') }).Count) $seedCount '9. NODESC emitted once per observed name-only skill'
Assert-Equal (@($facts | Where-Object { $_.StartsWith('##SEEDAGE') }).Count) 1 '9b. SEEDAGE age fact emitted'
Assert-True ((@($facts | Where-Object { $_.StartsWith('##COLLIDE') }).Count) -gt 0)  '10a. COLLIDE fires on REAL data (floor: an upper bound alone passes at zero, which is how a threshold set above the data ceiling stayed green)'
Assert-True ((@($facts | Where-Object { $_.StartsWith('##COLLIDE') }).Count) -lt 10) '10. collisions are signal not noise (under 10)'

Write-Host ""
Write-Host "  INFO  records=$($records.Count)  size=$sizeKB KB  derived=$($facts.Count)" -ForegroundColor Cyan
foreach ($k in @('##STALE','##COLLIDE','##ORPHAN','##NODESC','##SEEDAGE','##TODOLINK')) {
    Write-Host "  INFO  $k = $(@($facts | Where-Object { $_.StartsWith($k) }).Count)" -ForegroundColor Cyan
}

Exit-Tests -MinAssertions 12
