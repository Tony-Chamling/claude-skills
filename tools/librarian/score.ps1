# Router scorecard -- the right-hand side of the oracle.
#
# router_log.tsv records what the librarian SAID. This reads the session
# transcripts to find out what Tony's session then DID, and reports whether the
# two lined up. Run it by hand; nothing calls it from a hook.
#
#   powershell -File score.ps1              # report only
#   powershell -File score.ps1 -Apply       # also write a tuned threshold
#
# WHAT COUNTS AS A HIT. A surfaced record is "used" if a tool call later in the
# same session touched its path, its filename, or (for skills) invoked it by
# name. That is a deliberately strict test: an answer that merely reminded me
# something existed scores zero here. The number this prints is therefore a
# FLOOR on usefulness, not an estimate of it -- which is the right direction for
# a metric that will be used to justify changing the tool's behaviour.
#
# READ-ONLY except for router_threshold.txt under -Apply, and that file only
# moves a single integer the router already reads.

param(
    [string]$IndexDir = "C:\Users\MIS Lakshman\.claude\index",
    [switch]$Apply,
    [int]$MinTurns = 30,
    # Measured on the last 10 transcripts: sessions span a MEDIAN of 9.8 hours
    # and a maximum of 29.5. "Touched later in the same session" is therefore not
    # an oracle, it is a coincidence detector for anything Tony worked on that
    # day. A turn's credit ends at the next logged turn, or after this many
    # minutes, whichever comes first.
    [int]$WindowMinutes = 90,
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'

$logPath = Join-Path $IndexDir 'router_log.tsv'
if (-not (Test-Path $logPath)) {
    Write-Host "no router log yet at $logPath"
    Write-Host "the log fills up as you use Claude Code; come back after a few sessions."
    exit 0
}

# ---------------------------------------------------------------- read the log
function ConvertFrom-Field($s) {
    $out = New-Object System.Collections.Generic.List[hashtable]
    if (-not $s -or $s -eq '-') { return ,$out }
    foreach ($p in ($s -split '\|')) {
        # Log v2 appends "@n1t2p0". Strip it before locating the score, so v1
        # and v2 lines both parse through the same path.
        $comp = ''
        $at = $p.LastIndexOf('@')
        $body = $p
        if ($at -gt 0) { $comp = $p.Substring($at + 1); $body = $p.Substring(0, $at) }

        # LastIndexOf, not IndexOf: record names contain no colon today, but a
        # split on the first one would silently corrupt the score if one ever did.
        $i = $body.LastIndexOf(':')
        if ($i -lt 1) { continue }
        $sc = 0
        if (-not [int]::TryParse($body.Substring($i + 1), [ref]$sc)) { continue }
        $out.Add(@{ Name = $body.Substring(0, $i); Score = $sc; Comp = $comp })
    }
    return ,$out
}

$turns = New-Object System.Collections.Generic.List[hashtable]
foreach ($line in [System.IO.File]::ReadAllLines($logPath)) {
    if (-not $line -or $line.StartsWith('#')) { continue }
    $f = $line -split "`t"
    if ($f.Count -lt 7) { continue }

    $dto = [datetimeoffset]::MinValue
    if (-not [datetimeoffset]::TryParse($f[0], [ref]$dto)) { continue }
    $when = $dto.UtcDateTime

    $turns.Add(@{
        When       = $when
        Session    = $f[1]
        Transcript = $f[2]
        Threshold  = [int]$f[3]
        Emitted    = (ConvertFrom-Field $f[4])
        NearMiss   = (ConvertFrom-Field $f[5])
        Tokens     = $f[6]
    })
}

# Turns with no transcript are test harness runs, not real use.
$real = @($turns | Where-Object { $_.Transcript -and $_.Transcript -ne '-' -and (Test-Path $_.Transcript) })

if ($real.Count -eq 0) {
    Write-Host "router log has $($turns.Count) line(s) but none point at a readable transcript."
    Write-Host "nothing to score yet."
    exit 0
}

# ------------------------------------------------- resolve names back to paths
# The log stores names only, to stay small. Paths come from the current index,
# which means a record renamed since the emission simply fails to resolve and
# falls back to name matching. That is the correct failure: it under-counts.
$pathOf = @{}
$kindOf = @{}
$tsv = Join-Path $IndexDir 'library.tsv'
if (Test-Path $tsv) {
    foreach ($line in [System.IO.File]::ReadAllLines($tsv)) {
        if ($line.StartsWith('##')) { continue }
        $f = $line -split "`t"
        if ($f.Count -ne 9) { continue }
        $pathOf[$f[1]] = $f[2]
        $kindOf[$f[1]] = $f[0]
    }
}

# One path, four spellings: PowerShell writes C:\lib\a\SKILL.md, Git Bash writes
# /c/lib/a/SKILL.md, and the transcript stores either one JSON-escaped, so every
# separator arrives doubled. Comparing raw strings matched none of them -- the
# first version of this scorer only ever "matched" on a shared filename, which
# is why it scored two different skills as used off a single Read.
function ConvertTo-Comparable {
    param([string]$s)
    if (-not $s) { return '' }
    return ($s.ToLowerInvariant() -replace '\\+', '/')
}

# Every skill on disk is called SKILL.md and every app has a HANDOFF.md, so for
# these the filename identifies nothing. The parent folder is the name.
$GenericLeaves = @('skill.md', 'handoff.md', 'claude.md', 'readme.md',
                   'agents.md', 'agent.md', 'index.md', 'spec.md', 'notes.md')

function Get-Needles {
    param([string]$Name)
    $n = New-Object System.Collections.Generic.List[string]
    $p = $pathOf[$Name]
    if ($p) {
        $cp = ConvertTo-Comparable $p
        $n.Add($cp)
        $segs = @($cp -split '/' | Where-Object { $_ })
        if ($segs.Count -ge 1) {
            $leaf = $segs[-1]
            if ($GenericLeaves -contains $leaf) {
                if ($segs.Count -ge 2) { $n.Add($segs[-2] + '/' + $leaf) }
            }
            elseif ($leaf.Length -ge 5) {
                $n.Add('/' + $leaf)
            }
        }
    }
    # Skill records are invoked by name, not by path, so the name is a real
    # signal for them. For everything else a bare name in a command line is too
    # ambiguous to count -- 'website' and 'aayu' would match half the corpus.
    if ($kindOf[$Name] -eq 'skill' -and $Name.Length -ge 5) {
        $n.Add($Name.ToLowerInvariant())
    }
    return $n
}

# ------------------------------------------------------- read the transcripts
# Cached per transcript: a list of @{ When; Text } for every tool call made.
$touchCache = @{}

function Get-Touches {
    param([string]$Path)
    if ($touchCache.ContainsKey($Path)) { return $touchCache[$Path] }

    $list = New-Object System.Collections.Generic.List[hashtable]

    # A subagent's tool calls are NOT in the session transcript. They go to
    # <session-id>\subagents\agent-*.jsonl, a sibling directory, and nothing in
    # the main file references them (checked: 0 of 90 transcripts carry an
    # isSidechain line). Scoring only the main file therefore marks the exact
    # workflow this tool exists for -- ask @librarian, it reads the files, you
    # never open them yourself -- as a total miss.
    $sources = New-Object System.Collections.Generic.List[string]
    $sources.Add($Path)
    $subDir = Join-Path (Split-Path $Path -Parent) `
                        ((Split-Path $Path -Leaf) -replace '\.jsonl$', '')
    $subDir = Join-Path $subDir 'subagents'
    if (Test-Path $subDir) {
        foreach ($sf in (Get-ChildItem $subDir -File -Filter '*.jsonl' -ErrorAction SilentlyContinue)) {
            $sources.Add($sf.FullName)
        }
    }

    try {
      foreach ($src in $sources) {
        $last = [datetime]::MinValue
        foreach ($line in [System.IO.File]::ReadLines($src)) {
            # Cheap gate first. Parsing every line of a 4 MB transcript costs
            # seconds; only a fraction of lines carry a tool call.
            if ($line.IndexOf('"tool_use"') -lt 0) { continue }
            $o = $null
            try { $o = $line | ConvertFrom-Json } catch { continue }

            if ($o.timestamp) {
                $d = [datetimeoffset]::MinValue
                if ([datetimeoffset]::TryParse($o.timestamp, [ref]$d)) { $last = $d.UtcDateTime }
            }

            $content = $o.message.content
            if (-not $content) { continue }
            foreach ($b in @($content)) {
                if ($b.type -ne 'tool_use') { continue }
                # Serialize the INPUT only. The assistant's prose in the same
                # message must not count: the router's own emission gets echoed
                # back in text often enough that including it would let the log
                # score itself.
                $txt = ''
                try { $txt = ($b.input | ConvertTo-Json -Compress -Depth 6) } catch { }
                if ($b.name) { $txt = "$($b.name) $txt" }
                if ($txt) { $list.Add(@{ When = $last; Text = (ConvertTo-Comparable $txt) }) }
            }
        }
      }
    }
    catch { }

    $touchCache[$Path] = $list
    return $list
}

function Test-Used {
    param([string]$Name, [datetime]$After, [datetime]$Before, $Touches)
    $needles = Get-Needles $Name
    if ($needles.Count -eq 0) { return $false }
    foreach ($t in $Touches) {
        if ($t.When -lt $After) { continue }
        if ($t.When -gt $Before) { continue }
        foreach ($nd in $needles) {
            if ($t.Text.Contains($nd)) { return $true }
        }
    }
    return $false
}

# ------------------------------------------------------------------- score it
$stats = @{
    Turns = $real.Count; Emitting = 0; Silent = 0
    Records = 0; RecordsUsed = 0; TurnsUseful = 0
    SilentTouched = 0; SilentRecoverable = 0
}
# Threshold sweep: what would each candidate threshold have emitted, and how
# much of it would have been used? Scored over emitted AND near-miss records,
# which is why near misses are logged at all.
$sweep = @{}
foreach ($t in 3..9) { $sweep[$t] = @{ Emitted = 0; Used = 0; Turns = 0; UsefulTurns = 0 } }

# Per-kind, because the oracle is not kind-neutral and the headline number hides
# it. Measured over 1,461 real tool calls: touches per indexed record run 16.6
# for handoff, 4.8 claudemd, 4.3 skill, 1.2 memory, 0.6 vault -- a 28:1 spread.
# A threshold tuned on the blended figure will quietly push the router toward
# surfacing whatever is OPENABLE rather than whatever is USEFUL.
$byKind = @{}

# A turn's credit ends when the next turn in the same session begins. Without
# this an emission at 09:00 collects the hit for a file opened at 18:00 for
# entirely unrelated reasons, and every threshold looks good.
#
# The script blocks are load-bearing. In PS 5.1 `Group-Object Transcript` and
# `Sort-Object When` CANNOT read a hashtable key as a property: grouping collapses
# every record into one nameless group, and the sort silently REVERSES the list
# instead of ordering it -- no error either time. That handed each turn its
# predecessor's cap, including caps that fell before the turn began. Only the
# boundary unit test caught it. Never name a property here; always use { $_.X }.
$nextTurnAt = @{}
foreach ($grp in ($real | Group-Object { $_.Transcript })) {
    $ordered = @($grp.Group | Sort-Object { $_.When })
    for ($i = 0; $i -lt $ordered.Count; $i++) {
        $cap = $ordered[$i].When.AddMinutes($WindowMinutes)
        if ($i -lt $ordered.Count - 1) {
            $nxt = $ordered[$i + 1].When
            if ($nxt -lt $cap) { $cap = $nxt }
        }
        $nextTurnAt[('{0}|{1:o}' -f $ordered[$i].Transcript, $ordered[$i].When)] = $cap
    }
}

foreach ($turn in $real) {
    $touches = Get-Touches $turn.Transcript
    if ($touches.Count -eq 0) { continue }

    $key = '{0}|{1:o}' -f $turn.Transcript, $turn.When
    $until = if ($nextTurnAt.ContainsKey($key)) { $nextTurnAt[$key] } else { $turn.When.AddMinutes($WindowMinutes) }

    $all = @()
    $all += @($turn.Emitted)
    $all += @($turn.NearMiss)

    # Evaluate each candidate record once, then reuse the verdict at every
    # threshold. Re-testing per threshold would be seven transcript scans.
    $verdict = @{}
    foreach ($r in $all) {
        if (-not $verdict.ContainsKey($r.Name)) {
            $verdict[$r.Name] = (Test-Used -Name $r.Name -After $turn.When -Before $until -Touches $touches)
        }
    }

    if (@($turn.Emitted).Count -gt 0) {
        $stats.Emitting++
        $used = 0
        foreach ($r in $turn.Emitted) {
            $stats.Records++
            $k = $kindOf[$r.Name]; if (-not $k) { $k = 'gone' }
            if (-not $byKind.ContainsKey($k)) { $byKind[$k] = @{ Emitted = 0; Used = 0 } }
            $byKind[$k].Emitted++
            if ($verdict[$r.Name]) { $stats.RecordsUsed++; $used++; $byKind[$k].Used++ }
        }
        if ($used -gt 0) { $stats.TurnsUseful++ }
    }
    else {
        $stats.Silent++
        # A silent turn that went on to touch ANY indexed record is a recall
        # miss -- the librarian had the answer and kept it to itself.
        $touchedAnything = $false
        foreach ($r in $turn.NearMiss) { if ($verdict[$r.Name]) { $touchedAnything = $true; break } }
        if ($touchedAnything) { $stats.SilentTouched++; $stats.SilentRecoverable++ }
    }

    foreach ($thr in 3..9) {
        $would = @($all | Where-Object { $_.Score -ge $thr } | Sort-Object { -$_.Score } | Select-Object -First 4)
        if ($would.Count -eq 0) { continue }
        $sweep[$thr].Turns++
        $u = 0
        foreach ($r in $would) {
            $sweep[$thr].Emitted++
            if ($verdict[$r.Name]) { $sweep[$thr].Used++; $u++ }
        }
        if ($u -gt 0) { $sweep[$thr].UsefulTurns++ }
    }
}

# ---------------------------------------------------------------- print it out
function Pct($a, $b) { if ($b -eq 0) { return '  n/a' } return ('{0,4:N0}%' -f (100.0 * $a / $b)) }

$currentThr = if ($real.Count) { $real[-1].Threshold } else { 5 }

if (-not $Quiet) {
Write-Host ""
Write-Host "librarian router scorecard" -ForegroundColor Cyan
Write-Host "  log            $logPath"
Write-Host "  turns scored   $($stats.Turns)   (of $($turns.Count) logged; the rest are test runs or dead transcripts)"
Write-Host "  threshold now  $currentThr"
Write-Host ""
Write-Host "PRECISION  did a surfaced record actually get opened?"
Write-Host "  turns with an emission     $($stats.Emitting)"
Write-Host "  records surfaced           $($stats.Records)"
Write-Host "  records used               $($stats.RecordsUsed)  $(Pct $stats.RecordsUsed $stats.Records)"
Write-Host "  turns where >=1 was used   $($stats.TurnsUseful)  $(Pct $stats.TurnsUseful $stats.Emitting)"
Write-Host ""
Write-Host "RECALL     did a silent turn go on to use the library anyway?"
Write-Host "  silent turns               $($stats.Silent)"
Write-Host "  silent but library used    $($stats.SilentTouched)  $(Pct $stats.SilentTouched $stats.Silent)"
Write-Host "  (all of those had a near-miss record the router could have surfaced)"
Write-Host ""
Write-Host "BY KIND     the oracle is not kind-neutral -- read these before the headline"
Write-Host "  kind        surfaced  used  precision"
foreach ($k in ($byKind.Keys | Sort-Object)) {
    $b = $byKind[$k]
    Write-Host ("  {0,-10}  {1,8}  {2,4}  {3}" -f $k, $b.Emitted, $b.Used, (Pct $b.Used $b.Emitted))
}
Write-Host "  a vault or memory record scores near zero even when it was the right"
Write-Host "  answer: Tony rarely OPENS those, he reads what the router printed."
Write-Host ""
Write-Host "THRESHOLD SWEEP"
Write-Host "  thr   turns  records  used   precision   useful-turns"
foreach ($t in 3..9) {
    $s = $sweep[$t]
    $mark = if ($t -eq $currentThr) { ' <- in force' } else { '' }
    Write-Host ("  {0,3}   {1,5}  {2,7}  {3,4}   {4}       {5,5}{6}" -f `
        $t, $s.Turns, $s.Emitted, $s.Used, (Pct $s.Used $s.Emitted), (Pct $s.UsefulTurns $s.Turns), $mark)
}
Write-Host ""
}

# ------------------------------------------------------------ recommend / apply
if ($stats.Turns -lt $MinTurns) {
    Write-Host "VERDICT  not enough evidence yet: $($stats.Turns) scored turns, need $MinTurns." -ForegroundColor Yellow
    Write-Host "         keep using Claude Code and run this again. A threshold tuned on"
    Write-Host "         a dozen turns is taste with a percent sign after it."
    exit 0
}

# Pick the threshold with the best precision, and require it to beat the one in
# force by a real margin. Ties and near-ties keep the incumbent: churn in this
# number is worse than a slightly wrong value, because every change silently
# alters what Tony sees on every single prompt from then on.
$best = $currentThr
$bestP = if ($sweep[$currentThr].Emitted -gt 0) { 100.0 * $sweep[$currentThr].Used / $sweep[$currentThr].Emitted } else { 0 }
foreach ($t in 3..9) {
    $s = $sweep[$t]
    if ($s.Emitted -lt 10) { continue }        # too thin to trust
    $p = 100.0 * $s.Used / $s.Emitted
    if ($p -gt $bestP + 5.0) { $best = $t; $bestP = $p }
}

if ($best -eq $currentThr) {
    Write-Host "VERDICT  keep threshold $currentThr -- nothing beats it by more than 5 points." -ForegroundColor Green
    exit 0
}

Write-Host "VERDICT  threshold $best scores $([math]::Round($bestP))% precision vs $currentThr in force." -ForegroundColor Yellow
if (-not $Apply) {
    Write-Host "         re-run with -Apply to write it. Nothing has been changed."
    exit 0
}

$thrFile = Join-Path $IndexDir 'router_threshold.txt'
Set-Content -Path $thrFile -Value "$best" -Encoding ascii
Write-Host "         wrote $thrFile -- the router picks it up on the next prompt." -ForegroundColor Green
Write-Host "         delete that file to go back to the built-in 5."
