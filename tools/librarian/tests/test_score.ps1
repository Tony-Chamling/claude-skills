# The scorecard is the thing that will justify changing the router's behaviour,
# so it gets tested against a transcript whose answer is known by construction:
# one record that IS opened, one that is NOT, one opened BEFORE the emission,
# and a silent turn that goes on to use the library anyway.
#
# Testing it against the live log would only prove it runs.

$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Log.ps1"

$scratch = Join-Path $env:TEMP "librarian-score-$PID"
if (Test-Path $scratch) { Remove-Item $scratch -Recurse -Force }
New-Item -ItemType Directory -Path $scratch -Force | Out-Null

$enc = New-Object System.Text.UTF8Encoding($false)

# --- a library of three records --------------------------------------------
$lib = @(
    "skill`talpha-skill`tC:\lib\alpha\SKILL.md`t4`t2026-01-01`tabcd1234`ta|b`tdoes alpha`t-"
    "skill`tbeta-skill`tC:\lib\beta\SKILL.md`t4`t2026-01-01`tabcd1234`tc|d`tdoes beta`t-"
    "memory`tgamma-note`tC:\lib\gamma-note.md`t1`t2026-01-01`tabcd1234`t-`tabout gamma`t-"
) -join "`n"
[System.IO.File]::WriteAllText((Join-Path $scratch 'library.tsv'), $lib, $enc)

# --- a transcript ------------------------------------------------------------
# alpha-skill is opened by path AFTER the emission        -> used
# beta-skill  is opened BEFORE the emission and never again -> not used
# gamma-note  is opened after the SILENT turn             -> a recall miss
function New-ToolUse($ts, $name, $inputJson) {
    return (@{
        timestamp = $ts
        message = @{ content = @(@{ type = 'tool_use'; name = $name; input = (ConvertFrom-Json $inputJson) }) }
    } | ConvertTo-Json -Compress -Depth 8)
}

$tr = Join-Path $scratch 'transcript.jsonl'
$lines = @(
    (New-ToolUse '2026-08-15T09:00:00Z' 'Read' '{"file_path":"C:\\lib\\beta\\SKILL.md"}')
    (New-ToolUse '2026-08-15T10:05:00Z' 'Read' '{"file_path":"C:\\lib\\alpha\\SKILL.md"}')
    (New-ToolUse '2026-08-15T11:05:00Z' 'Read' '{"file_path":"C:\\lib\\gamma-note.md"}')
)
[System.IO.File]::WriteAllText($tr, ($lines -join "`n") + "`n", $enc)

# --- the log -----------------------------------------------------------------
# 10:00Z emission (alpha + beta), then an 11:00Z silent turn with gamma near.
$log = @(
    "# librarian router log v1`tts`tsession`ttranscript`tthreshold`temitted`tnearmiss`ttokens"
    "2026-08-15T10:00:00+00:00`ts1`t$tr`t5`talpha-skill:8|beta-skill:6`t-`talpha,beta"
    "2026-08-15T11:00:00+00:00`ts1`t$tr`t5`t-`tgamma-note:4`tgamma"
    "2026-08-15T12:00:00+00:00`ts1`t-`t5`talpha-skill:9`t-`tignored"
) -join "`n"
[System.IO.File]::WriteAllText((Join-Path $scratch 'router_log.tsv'), $log + "`n", $enc)

$out = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch) -join "`n"

Assert-Equal $LASTEXITCODE 0 'score.ps1 exits 0'
Assert-Match $out 'turns scored   2' 'the transcript-less line is excluded from scoring'
Assert-Match $out 'records surfaced           2' 'both emitted records counted'
Assert-Match $out 'records used               1' 'only the record opened AFTER the emission counts'
Assert-Match $out 'silent turns               1' 'the silent turn is scored, not dropped'
Assert-Match $out 'silent but library used    1' 'a silent turn that used the library is a recall miss'

# --- the evidence floor must hold -------------------------------------------
Assert-Match $out 'not enough evidence yet' 'refuses to recommend on 2 turns'
Assert-True ($out -notmatch 'wrote ') 'writes no threshold file without evidence'
Assert-True (-not (Test-Path (Join-Path $scratch 'router_threshold.txt'))) 'no threshold file created'

# --- -Apply must still respect the floor ------------------------------------
$out2 = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch -Apply) -join "`n"
Assert-True (-not (Test-Path (Join-Path $scratch 'router_threshold.txt'))) '-Apply below the floor still writes nothing'

# --- a missing log must not throw -------------------------------------------
$empty = Join-Path $scratch 'empty'
New-Item -ItemType Directory -Path $empty -Force | Out-Null
$out3 = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $empty) -join "`n"
Assert-Equal $LASTEXITCODE 0 'exits 0 with no log at all'
Assert-Match $out3 'no router log yet' 'says so plainly instead of failing'

# --- a corrupt log line must be skipped, not fatal --------------------------
$bad = "garbage`tnot`ta`treal`tline`tat`tall`n" + $log + "`n"
[System.IO.File]::WriteAllText((Join-Path $scratch 'router_log.tsv'), $bad, $enc)
$out4 = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch) -join "`n"
Assert-Equal $LASTEXITCODE 0 'exits 0 with an unparseable line in the log'
Assert-Match $out4 'turns scored   2' 'the bad line is skipped and the good ones still score'

# --- REGRESSION: a subagent's reads must count -------------------------------
# The @librarian agent's tool calls go to <session>\subagents\agent-*.jsonl, NOT
# into the session transcript. Scoring only the main file marked the workflow
# this tool exists for as a total miss.
$scratch2 = Join-Path $env:TEMP "librarian-score2-$PID"
if (Test-Path $scratch2) { Remove-Item $scratch2 -Recurse -Force }
New-Item -ItemType Directory -Path $scratch2 -Force | Out-Null
[System.IO.File]::WriteAllText((Join-Path $scratch2 'library.tsv'), $lib, $enc)

$mainTr = Join-Path $scratch2 'sess.jsonl'
# The main transcript touches nothing at all.
[System.IO.File]::WriteAllText($mainTr,
    (New-ToolUse '2026-08-15T10:01:00Z' 'Bash' '{"command":"git status"}') + "`n", $enc)
$subDir = Join-Path $scratch2 'sess\subagents'
New-Item -ItemType Directory -Path $subDir -Force | Out-Null
[System.IO.File]::WriteAllText((Join-Path $subDir 'agent-x.jsonl'),
    (New-ToolUse '2026-08-15T10:02:00Z' 'Read' '{"file_path":"C:\\lib\\alpha\\SKILL.md"}') + "`n", $enc)

[System.IO.File]::WriteAllText((Join-Path $scratch2 'router_log.tsv'),
    "2026-08-15T10:00:00+00:00`ts9`t$mainTr`t5`talpha-skill:8`t-`talpha`n", $enc)

$sub = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch2) -join "`n"
Assert-Match $sub 'records used               1' 'a read made only by a subagent still counts as used'
Assert-Match $sub 'skill' 'the by-kind breakdown names the kind'

# --- REGRESSION: credit must not run to the end of a 9-hour session ----------
# Same fixture, but the read happens 4 hours after the emission.
[System.IO.File]::WriteAllText((Join-Path $subDir 'agent-x.jsonl'),
    (New-ToolUse '2026-08-15T14:02:00Z' 'Read' '{"file_path":"C:\\lib\\alpha\\SKILL.md"}') + "`n", $enc)
$late = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch2) -join "`n"
Assert-Match $late 'records used               0' 'a touch 4h later is outside the 90-minute window'
$wide = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch2 -WindowMinutes 300) -join "`n"
Assert-Match $wide 'records used               1' 'a wider window is honoured when asked for'

# --- REGRESSION: the next turn ends the previous turn's credit ---------------
[System.IO.File]::WriteAllText((Join-Path $scratch2 'router_log.tsv'), (@(
    "2026-08-15T10:00:00+00:00`ts9`t$mainTr`t5`talpha-skill:8`t-`talpha"
    "2026-08-15T10:30:00+00:00`ts9`t$mainTr`t5`tbeta-skill:8`t-`tbeta"
) -join "`n") + "`n", $enc)
[System.IO.File]::WriteAllText((Join-Path $subDir 'agent-x.jsonl'),
    (New-ToolUse '2026-08-15T11:00:00Z' 'Read' '{"file_path":"C:\\lib\\alpha\\SKILL.md"}') + "`n", $enc)
$boundary = (& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\score.ps1" -IndexDir $scratch2) -join "`n"
Assert-Match $boundary 'records used               0' 'a later turn ends the earlier turn''s claim on a touch'

Remove-Item $scratch2 -Recurse -Force
Remove-Item $scratch -Recurse -Force
Exit-Tests -MinAssertions 19
