# context-cost.ps1 - measure what a Claude Code session costs you before it does any work.
# Run it, note the number, prune plugins, open a NEW session, run it again. That delta is your saving.

param(
    [string]$ProjectDir = "$env:USERPROFILE\.claude\projects\C--Users-MIS-Lakshman",
    [string]$SessionId,                     # pass the guid (or its first 8 chars) to measure a specific session
    [double]$PriceIn = 5.0                  # $/MTok base input. Opus 5 = 5.00, Sonnet 5 = 3.00, Haiku 4.5 = 1.00
)

# Billing weights relative to base input price (Anthropic prompt caching):
#   cache read 0.1x | cache write 1.25x (5m TTL) / 2x (1h TTL) | fresh input 1x | output 5x
# Summing the four raw counts as if they were equal - which this script used to do -
# overstates cost by ~2x in a cache-heavy session and hides where the money actually goes.
$W_READ = 0.1; $W_W5 = 1.25; $W_W1H = 2.0; $W_FRESH = 1.0; $W_OUT = 5.0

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

# Claude Code writes ONE jsonl line per content block (thinking / text / tool_use), and
# every one of those lines repeats the SAME message.usage. Counting per line double- and
# triple-counts any turn that used tools, so the error grows exactly when you are doing
# real work (2026-08-25: 48 usage lines for 20 actual API calls - a 2.4x overstatement).
# Dedupe on message.id: one row per real API call.
$seen  = @{}
$lines = 0
$turns = @()
Get-Content $f.FullName | ForEach-Object {
    try { $o = $_ | ConvertFrom-Json } catch { return }
    $u = $o.message.usage
    if (-not $u) { return }
    $lines++
    $id = $o.message.id
    if ($id) {
        if ($seen.ContainsKey($id)) { return }
        $seen[$id] = $true
    }
    $cc = $u.cache_creation
    $turns += [PSCustomObject]@{
        n     = $turns.Count + 1
        w5    = [int]$cc.ephemeral_5m_input_tokens
        w1h   = [int]$cc.ephemeral_1h_input_tokens
        write = [int]$u.cache_creation_input_tokens
        read  = [int]$u.cache_read_input_tokens
        fresh = [int]$u.input_tokens
        out   = [int]$u.output_tokens
    }
}

if ($turns.Count -eq 0) { "Transcript has no billed turns yet - send one message first."; exit 1 }

$W5    = [int64]($turns | Measure-Object -Property w5    -Sum).Sum
$W1H   = [int64]($turns | Measure-Object -Property w1h   -Sum).Sum
$WRITE = [int64]($turns | Measure-Object -Property write -Sum).Sum
$READ  = [int64]($turns | Measure-Object -Property read  -Sum).Sum
$FRESH = [int64]($turns | Measure-Object -Property fresh -Sum).Sum
$OUT   = [int64]($turns | Measure-Object -Property out   -Sum).Sum

# Older transcripts have no cache_creation TTL breakdown. Assume 5m (the cheaper weight)
# and SAY SO, rather than silently weighting every write to zero.
$ttlNote = ''
if (($W5 + $W1H) -eq 0 -and $WRITE -gt 0) {
    $W5 = $WRITE
    $ttlNote = '  (no TTL breakdown in transcript - assumed 5m/1.25x, so this is a FLOOR)'
} elseif ($W1H -gt 0 -and $W5 -eq 0) {
    $ttlNote = '  (all 1h TTL, 2x)'
} elseif ($W5 -gt 0 -and $W1H -gt 0) {
    $ttlNote = "  ($W5 @5m + $W1H @1h)"
}

$raw = $WRITE + $READ + $FRESH + $OUT
$eW  = $W5 * $W_W5 + $W1H * $W_W1H
$eR  = $READ * $W_READ
$eF  = $FRESH * $W_FRESH
$eO  = $OUT * $W_OUT
$eff = $eW + $eR + $eF + $eO

# The first usage-bearing entry can be all zeros (resumed sessions, synthetic entries).
# Taking it blindly reports a startup cost of 0 - which reads as "free" rather than
# "not measured", the most dangerous way for an instrument to fail. Take the first turn
# that actually carries cache tokens.
$t1 = $turns | Where-Object { ($_.write + $_.read) -gt 0 } | Select-Object -First 1
if (-not $t1) { "No turn in this transcript carries cache tokens - nothing to measure."; exit 1 }
$startup = $t1.write + $t1.read

function Pct($part) { if ($eff -gt 0) { $part / $eff * 100 } else { 0 } }

"SESSION      : $($f.BaseName)"
"started      : $($f.CreationTime.ToString('yyyy-MM-dd HH:mm:ss'))"
"API calls    : {0,12:N0}   (from {1:N0} usage lines - one per content block)" -f $turns.Count, $lines
""
"STARTUP CONTEXT (first billed call, before any work)"
"  cache_write: {0,12:N0}" -f $t1.write
"  cache_read : {0,12:N0}" -f $t1.read
"  TOTAL      : {0,12:N0}   <-- this is the number to shrink" -f $startup
""
"WHOLE SESSION - raw tokens"
"  cache_write: {0,12:N0}{1}" -f $WRITE, $ttlNote
"  cache_read : {0,12:N0}" -f $READ
"  fresh input: {0,12:N0}" -f $FRESH
"  output     : {0,12:N0}" -f $OUT
"  raw total  : {0,12:N0}   (do NOT read this as cost - the four are priced differently)" -f $raw
""
"WHOLE SESSION - effective cost (billing-weighted, in base-input-equivalent tokens)"
"  cache_write: {0,12:N0}  {1,5:N1}%" -f [int64]$eW, (Pct $eW)
"  cache_read : {0,12:N0}  {1,5:N1}%" -f [int64]$eR, (Pct $eR)
"  fresh input: {0,12:N0}  {1,5:N1}%" -f [int64]$eF, (Pct $eF)
"  output     : {0,12:N0}  {1,5:N1}%" -f [int64]$eO, (Pct $eO)
"  EFFECTIVE  : {0,12:N0}   = `${1:N2} at `${2:N2}/MTok base input" -f [int64]$eff, ($eff / 1000000 * $PriceIn), $PriceIn
""
# A big cache_write AFTER startup means the cached prefix was thrown away and rebuilt at
# write price - model switch, edited CLAUDE.md/skill, or TTL expiry. These are usually the
# single most expensive events in a session and they do no work at all.
$rebuilds = $turns | Where-Object { $_.n -gt $t1.n -and $_.write -gt ($startup * 0.25) } | Sort-Object write -Descending | Select-Object -First 3
if ($rebuilds) {
    "CACHE REBUILDS after startup - prefix thrown away and re-paid at write price"
    foreach ($r in $rebuilds) {
        "  call #{0,-4} {1,10:N0} written, {2,10:N0} read   <-- rebuilt, no work done for it" -f $r.n, $r.write, $r.read
    }
    "  Causes: switching model mid-session, editing CLAUDE.md or a loaded skill, TTL expiry."
}
