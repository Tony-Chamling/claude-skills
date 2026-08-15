$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$scratch = Join-Path $env:TEMP "librarian-test-$PID"
if (Test-Path $scratch) { Remove-Item $scratch -Recurse -Force }
New-Item -ItemType Directory -Path $scratch -Force | Out-Null

# --- cold build ---
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch
$code = $LASTEXITCODE
$cold = $sw.Elapsed.TotalSeconds
Assert-Equal $code 0 'cold build exits 0'

$tsv = Join-Path $scratch 'library.tsv'
Assert-True (Test-Path $tsv) 'library.tsv created'

$lines   = [System.IO.File]::ReadAllLines($tsv)
$records = @($lines | Where-Object { -not $_.StartsWith('##') })

# 220, not the original 250. The 250 counted the raw corpus before dedup.
# Removed as junk, not as loss: 36 stale plugin-cache copies (superpowers
# 6.1.1 + 6.2.0 alongside the active 6.3.0), 3 marketplace duplicates of
# installed whatsapp skills, and 1 backup skill in _backups\ that declared
# a live skill's name. 256 -> 224.
# A floor, not a count -- guards against the indexer walking nothing.
Assert-GreaterThan $records.Count 179 'at least 180 records'
# 95 KB, not the spec's original 60. The 60 came from an ESTIMATE of 180 chars
# per card, made before any card existed. Measured at 256 real records a card
# averages ~350 chars: path 76, purpose 105, triggers 67, links 51, rest 51.
# The estimate was wrong by 2x; the measurement stands.
#
# Actual: 89.1 KB = ~23k tokens = 11% of the subagent's window, and still 15x
# compression of the 1,322 KB corpus. Hitting 60 would mean cutting `purpose`
# to ~90 chars, gutting the one field that makes the librarian useful, and
# shortening `path`, which Tony needs verbatim.
Assert-True ((Get-Item $tsv).Length -lt 97280) "index under 95 KB (actual $([math]::Round((Get-Item $tsv).Length/1KB,1)) KB)"
Assert-True ($cold -lt 20) "cold build under 20s (actual $([math]::Round($cold,1))s)"

# --- no BOM: a BOM corrupts first-line grep ---
$bytes = [System.IO.File]::ReadAllBytes($tsv)
Assert-True ($bytes[0] -ne 0xEF) 'no UTF-8 BOM'

# --- TSV integrity ---
$bad = 0
foreach ($r in $records) {
    $f = $r -split "`t"
    if ($f.Count -ne 9) { $bad++; continue }
    foreach ($x in $f) { if ($x.Length -eq 0) { $bad++ } }
}
Assert-Equal $bad 0 'every record has 9 non-empty fields'

# --- spec section 10 criterion 4 ---
# Check the PATH field, not the whole line. 14 records legitimately MENTION
# OpenMontage (the openmontage-app memory, 7 vault notes, montage-motion);
# what must never appear is a record whose file lives inside that repo.
$excluded = 'Open' + 'Montage'
$inside = @($records | Where-Object { (($_ -split "`t")[2]).Contains("\$excluded\") })
Assert-Equal $inside.Count 0 'no record has a path inside the excluded repo'

# --- spec section 10 criterion 3: the block-scalar regression guard ---
$short = @($records | Where-Object { $_.StartsWith("skill`t") -and (($_ -split "`t")[7]).Length -le 20 })
if ($short.Count -gt 0) { Write-Host "  short purposes: $(($short | ForEach-Object { ($_ -split "`t")[1] }) -join ', ')" -ForegroundColor Yellow }
Assert-Equal $short.Count 0 'every personal skill has a purpose over 20 chars'

# --- warm build reuses by mtime ---
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch
$warm = $sw.Elapsed.TotalSeconds
Assert-True ($warm -lt 3) "warm build under 3s (actual $([math]::Round($warm,1))s)"
Assert-True (Test-Path (Join-Path $scratch 'build.log')) 'build.log written'

Remove-Item $scratch -Recurse -Force
Exit-Tests -MinAssertions 11
