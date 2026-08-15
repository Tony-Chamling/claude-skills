# Router emission log -- the librarian's only feedback channel.
#
# WHY THIS EXISTS. Until now the router had no idea whether any pointer it
# surfaced was ever useful. Precision was hand-scored once, on ten prompts I
# wrote myself, which is taste dressed up as a number. A self-improving agent
# with no oracle does not improve, it drifts.
#
# Every UserPromptSubmit turn appends ONE line here, INCLUDING the silent ones.
# Silences matter as much as emissions: a turn where the router said nothing and
# the session then went and opened an indexed file is a RECALL miss, and it is
# completely invisible unless the silence was recorded. Logging only the hits
# would build a scoreboard that can only ever go up.
#
# This file is the left-hand side of the oracle. score.ps1 supplies the right-
# hand side by reading what the session actually touched afterwards.
#
# Lives in the index dir, never in git: machine-local, append-only, grows
# forever, and carries prompt tokens.

# Schema history:
#   1 -> name:score
#   2 -> name:score@n<N>t<N>p<N> -- per-component hit counts, so the log can be
#        replayed against any future weighting without recollecting. v1 lines
#        still parse; they simply carry no component breakdown.
$script:LogSchema = 2
$script:LogMaxBytes = 2MB

function Format-LogField {
    param($Items)
    # Items: array of hashtables with Name, Score and optionally Comp.
    if (-not $Items -or @($Items).Count -eq 0) { return '-' }
    $parts = foreach ($i in @($Items)) {
        if ($i.Comp) { "$($i.Name):$($i.Score)@$($i.Comp)" } else { "$($i.Name):$($i.Score)" }
    }
    return ($parts -join '|')
}

function Write-RouterLog {
    param(
        [string]$IndexDir,
        [string]$SessionId,
        [string]$TranscriptPath,
        [int]$Threshold,
        $Emitted,
        $NearMiss,
        [string[]]$Tokens
    )
    # This runs inside a hook that must never block a prompt. Every failure here
    # -- unwritable dir, a second session appending at the same instant, a
    # locked file -- is swallowed. A lost log line is a rounding error; a thrown
    # exception costs Tony a turn.
    try {
        if (-not $IndexDir) { return }
        if (-not (Test-Path $IndexDir)) { return }

        $path = Join-Path $IndexDir 'router_log.tsv'

        # Bounded growth. One line is ~200 bytes, so 2 MB is roughly 10,000
        # turns of history -- far more than any analysis needs.
        if (Test-Path $path) {
            $len = (Get-Item $path).Length
            if ($len -gt $script:LogMaxBytes) {
                Move-Item $path (Join-Path $IndexDir 'router_log.1.tsv') -Force
            }
        }

        $header = $null
        if (-not (Test-Path $path)) {
            $header = "# librarian router log v$($script:LogSchema)`t" +
                      "ts`tsession`ttranscript`tthreshold`temitted`tnearmiss`ttokens`n"
        }

        # Round-trip format, so the +05:30 offset is on the line. Transcript
        # timestamps are UTC; a bare local time here would put every emission
        # five and a half hours after the tool calls it was meant to precede,
        # and the scorecard would read 0% with nothing visibly wrong.
        $ts   = (Get-Date).ToString('o')
        $sid  = if ($SessionId) { $SessionId } else { '-' }
        $tp   = if ($TranscriptPath) { $TranscriptPath } else { '-' }
        $tok  = if ($Tokens -and $Tokens.Count) { ($Tokens -join ',') } else { '-' }

        $line = "$ts`t$sid`t$tp`t$Threshold`t" +
                "$(Format-LogField $Emitted)`t$(Format-LogField $NearMiss)`t$tok`n"

        # No BOM. Set-Content -Encoding utf8 writes one in PS 5.1, and a BOM
        # halfway down an append-only file is a parse error waiting to happen.
        $enc = New-Object System.Text.UTF8Encoding($false)
        if ($header) { [System.IO.File]::AppendAllText($path, $header, $enc) }
        [System.IO.File]::AppendAllText($path, $line, $enc)
    }
    catch { }
}
