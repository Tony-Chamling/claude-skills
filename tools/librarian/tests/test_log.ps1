$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Log.ps1"

$scratch = Join-Path $env:TEMP "librarian-log-$PID"
if (Test-Path $scratch) { Remove-Item $scratch -Recurse -Force }
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
$logPath = Join-Path $scratch 'router_log.tsv'

# --- an ordinary emission ----------------------------------------------------
Write-RouterLog -IndexDir $scratch -SessionId 's1' -TranscriptPath 'C:\t.jsonl' -Threshold 5 `
    -Emitted @(@{ Name = 'alpha-skill'; Score = 8 }, @{ Name = 'beta-skill'; Score = 6 }) `
    -NearMiss @(@{ Name = 'gamma-note'; Score = 4 }) -Tokens @('invoice', 'ocr')

Assert-True (Test-Path $logPath) 'the log file is created on first write'
$lines = @(Get-Content $logPath)
Assert-Equal $lines.Count 2 'header plus one record'
Assert-Match $lines[0] '^# librarian router log v\d' 'the header names its schema version'
Assert-Match $lines[1] 'alpha-skill:8\|beta-skill:6' 'emitted records carry their scores'
Assert-Match $lines[1] 'gamma-note:4' 'near misses are recorded'

# --- v2: component breakdown, so weights stay tunable from old data ---------
Write-RouterLog -IndexDir $scratch -SessionId 's1' -TranscriptPath 'C:\t.jsonl' -Threshold 5 `
    -Emitted @(@{ Name = 'comp-skill'; Score = 8; Comp = 'n1t1p1' }) -NearMiss @() -Tokens @('x','y')
$lines = @(Get-Content $logPath)
Assert-Match $lines[-1] 'comp-skill:8@n1t1p1' 'the per-component hit counts are logged'
Assert-Match $lines[0] 'log v2' 'the header advertises schema 2'

# BOM check. Set-Content -Encoding utf8 writes one in PS 5.1, and a BOM in the
# middle of an append-only file breaks the reader at exactly the wrong moment.
$bytes = [System.IO.File]::ReadAllBytes($logPath)
Assert-True (-not ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB)) 'no UTF-8 BOM'

# The timestamp must carry its offset, or the scorer compares IST to UTC and
# every emission looks like it happened after the tools it preceded.
$ts = ($lines[1] -split "`t")[0]
$dto = [datetimeoffset]::MinValue
Assert-True ([datetimeoffset]::TryParse($ts, [ref]$dto)) "timestamp parses with an offset: $ts"

# --- a silent turn is still a data point ------------------------------------
Write-RouterLog -IndexDir $scratch -SessionId 's1' -TranscriptPath 'C:\t.jsonl' -Threshold 5 `
    -Emitted @() -NearMiss @() -Tokens @('budget', 'variance')
$lines = @(Get-Content $logPath)
$f = $lines[-1] -split "`t"
Assert-Equal $f[4] '-' 'a silent turn records an empty emission explicitly'

# --- nothing here may ever throw --------------------------------------------
$threw = $false
try {
    Write-RouterLog -IndexDir 'Q:\does\not\exist' -SessionId 's' -TranscriptPath 't' -Threshold 5 `
        -Emitted @() -NearMiss @() -Tokens @('a')
    Write-RouterLog -IndexDir $null -SessionId $null -TranscriptPath $null -Threshold 5 `
        -Emitted $null -NearMiss $null -Tokens $null
} catch { $threw = $true }
Assert-True (-not $threw) 'a bad index dir or all-null input is swallowed, never thrown'

# --- rotation keeps the log bounded -----------------------------------------
$script:LogMaxBytes = 200
for ($i = 0; $i -lt 6; $i++) {
    Write-RouterLog -IndexDir $scratch -SessionId "s$i" -TranscriptPath 'C:\t.jsonl' -Threshold 5 `
        -Emitted @(@{ Name = 'padding-record-name'; Score = 7 }) -NearMiss @() -Tokens @('a', 'b')
}
Assert-True (Test-Path (Join-Path $scratch 'router_log.1.tsv')) 'the log rotates instead of growing forever'
Assert-True ((Get-Item $logPath).Length -le 1000) 'the live log is small again after rotating'

# --- the REAL hook path: stdin JSON in, log line out ------------------------
# -PromptOverride skips logging on purpose, so this has to drive route.ps1 the
# way Claude Code does -- which also makes it the only test that exercises
# session_id and transcript_path parsing at all.
$idx = Join-Path $scratch 'idx'
New-Item -ItemType Directory -Path $idx -Force | Out-Null
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $idx | Out-Null

$routeLog = Join-Path $idx 'router_log.tsv'
function Invoke-Hook($prompt) {
    $payload = @{
        prompt          = $prompt
        session_id      = 'sess-abc'
        transcript_path = 'C:\fake\transcript.jsonl'
    } | ConvertTo-Json -Compress
    return (($payload | & powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir $idx) -join "`n")
}

$out = Invoke-Hook "do I already have something that does OCR on invoices?"
Assert-True (Test-Path $routeLog) 'the hook path logs the turn it just handled'
Assert-True ($out -notmatch 'router_log') 'logging never leaks into the hook stdout'
$f = ((Get-Content $routeLog)[-1] -split "`t")
Assert-Equal $f[1] 'sess-abc' 'session_id is read off the hook payload'
Assert-Equal $f[2] 'C:\fake\transcript.jsonl' 'transcript_path is read off the hook payload'
Assert-Match $f[4] 'invoice' 'the emitted records are what got logged'

# -PromptOverride must stay out of the log entirely.
$before = (@(Get-Content $routeLog)).Count
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir $idx `
    -PromptOverride "do I already have something that does OCR on invoices?" | Out-Null
Assert-Equal (@(Get-Content $routeLog)).Count $before 'a -PromptOverride probe never touches the log'

# --- a learned threshold is honoured, and only within sane bounds -----------
Set-Content -Path (Join-Path $idx 'router_threshold.txt') -Value '99' -Encoding ascii
$out = Invoke-Hook "do I already have something that does OCR on invoices?"
Assert-Match $out 'invoice' 'an out-of-range threshold falls back to the built-in 5'
$thr = ((Get-Content $routeLog)[-1] -split "`t")[3]
Assert-Equal $thr '5' 'the log records the threshold actually used, not the one on disk'

Set-Content -Path (Join-Path $idx 'router_threshold.txt') -Value '9' -Encoding ascii
Invoke-Hook "do I already have something that does OCR on invoices?" | Out-Null
$thr = ((Get-Content $routeLog)[-1] -split "`t")[3]
Assert-Equal $thr '9' 'an in-range threshold is picked up from disk'

Remove-Item $scratch -Recurse -Force
Exit-Tests -MinAssertions 20
