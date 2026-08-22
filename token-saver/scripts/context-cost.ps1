# context-cost.ps1 - measure what a Claude Code session costs you before it does any work.
# Run it, note the number, prune plugins, open a NEW session, run it again. That delta is your saving.

param(
    [string]$ProjectDir = "$env:USERPROFILE\.claude\projects\C--Users-MIS-Lakshman",
    [string]$SessionId                      # pass the guid (or its first 8 chars) to measure a specific session
)

$all = Get-ChildItem $ProjectDir -Filter *.jsonl
if (-not $all) { "No session transcript found in $ProjectDir"; exit 1 }

if ($SessionId) {
    $f = $all | Where-Object { $_.BaseName -like "$SessionId*" } | Select-Object -First 1
    if (-not $f) { "No transcript matching '$SessionId' in $ProjectDir"; exit 1 }
} else {
    $f = $all | Sort-Object CreationTime -Descending | Select-Object -First 1
}

# CreationTime picks the newest-CREATED transcript. That is wrong whenever a second
# session is open - it silently measures the other one. Surface the ambiguity rather
# than reporting a confident number for the wrong session (2026-08-22: it did exactly
# that, reporting a concurrent session's 62,306 as if it were this session's 62,008).
if (-not $SessionId) {
    $active = $all | Where-Object { $_.LastWriteTime -gt (Get-Date).AddMinutes(-30) }
    if ($active.Count -gt 1) {
        "WARNING: $($active.Count) sessions were active in the last 30 min. Measuring the newest-created one."
        foreach ($a in ($active | Sort-Object CreationTime -Descending)) {
            $mark = if ($a.FullName -eq $f.FullName) { '->' } else { '  ' }
            "  $mark $($a.BaseName.Substring(0,8))  born $($a.CreationTime.ToString('HH:mm:ss'))  last activity $($a.LastWriteTime.ToString('HH:mm:ss'))"
        }
        "  Re-run with -SessionId <first-8-chars> to measure a specific one."
        ""
    }
}

$turns = @()
Get-Content $f.FullName | ForEach-Object {
    try { $o = $_ | ConvertFrom-Json } catch { return }
    $u = $o.message.usage
    if ($u) {
        $turns += [PSCustomObject]@{
            write = [int]$u.cache_creation_input_tokens
            read  = [int]$u.cache_read_input_tokens
            fresh = [int]$u.input_tokens
            out   = [int]$u.output_tokens
        }
    }
}

if ($turns.Count -eq 0) { "Transcript has no billed turns yet - send one message first."; exit 1 }

# The first usage-bearing entry can be all zeros (resumed sessions, synthetic entries).
# Taking it blindly reports a startup cost of 0 - which reads as "free" rather than
# "not measured", the most dangerous way for an instrument to fail. Take the first turn
# that actually carries cache tokens.
$t1 = $turns | Where-Object { ($_.write + $_.read) -gt 0 } | Select-Object -First 1
if (-not $t1) { "No turn in this transcript carries cache tokens - nothing to measure."; exit 1 }
$startup = $t1.write + $t1.read
$total   = ($turns | Measure-Object -Property write -Sum).Sum +
           ($turns | Measure-Object -Property read  -Sum).Sum +
           ($turns | Measure-Object -Property fresh -Sum).Sum +
           ($turns | Measure-Object -Property out   -Sum).Sum

"SESSION      : $($f.BaseName)"
"started      : $($f.CreationTime.ToString('yyyy-MM-dd HH:mm:ss'))"
"billed turns : {0,12:N0}" -f $turns.Count
""
"STARTUP CONTEXT (turn 1, before any work)"
"  cache_write: {0,12:N0}" -f $t1.write
"  cache_read : {0,12:N0}" -f $t1.read
"  TOTAL      : {0,12:N0}   <-- this is the number to shrink" -f $startup
""
"WHOLE SESSION"
"  total tok  : {0,12:N0}" -f $total
"  output     : {0,12:N0}  ({1:N1}%)" -f ($turns | Measure-Object -Property out -Sum).Sum, (($turns | Measure-Object -Property out -Sum).Sum / $total * 100)
"  startup re-read across all turns: {0,12:N0}  ({1:N1}% of session)" -f ($startup * $turns.Count), ($startup * $turns.Count / $total * 100)
