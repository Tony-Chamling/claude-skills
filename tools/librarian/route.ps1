# UserPromptSubmit hook: injects a few pointers into the library, or nothing.
#
# Fires on EVERY prompt. Injecting the 80 KB catalogue here would cost more per
# session than the problem it solves, so the emission is hard-capped at 600
# characters and silence is the normal case.
#
# This hook must never block a prompt: every path exits 0.

param(
    [string]$IndexDir = "C:\Users\MIS Lakshman\.claude\index",
    [string]$PromptOverride = $null
)

try {
    . "$PSScriptRoot\lib\Sanitize.ps1"
    . "$PSScriptRoot\lib\Log.ps1"

    $prompt = $PromptOverride
    $sessionId = $null
    $transcript = $null
    if (-not $prompt) {
        $raw = [Console]::In.ReadToEnd()
        if ($raw) {
            $obj = $raw | ConvertFrom-Json
            $prompt = $obj.prompt
            # The hook payload carries these two. They are what makes the log
            # reconcilable: without the transcript path, score.ps1 has no way to
            # find out what the session did after the emission.
            $sessionId  = $obj.session_id
            $transcript = $obj.transcript_path
        }
    }
    if ([string]::IsNullOrWhiteSpace($prompt)) { exit 0 }

    $tsv = Join-Path $IndexDir 'library.tsv'
    if (-not (Test-Path $tsv)) { exit 0 }

    # The threshold is the one number the librarian is allowed to learn. It
    # stays 5 unless score.ps1 -Apply has written evidence for another value,
    # and that command is run by hand -- the agent never retunes itself in the
    # background off a handful of turns.
    $Threshold = 5
    $thrFile = Join-Path $IndexDir 'router_threshold.txt'
    if (Test-Path $thrFile) {
        $t = 0
        if ([int]::TryParse((Get-Content $thrFile -TotalCount 1).Trim(), [ref]$t)) {
            if ($t -ge 3 -and $t -le 9) { $Threshold = $t }
        }
    }

    $tokens = Get-Tokens $prompt 10
    if ($tokens.Count -lt 2) { exit 0 }

    $scored = New-Object System.Collections.Generic.List[hashtable]
    $near   = New-Object System.Collections.Generic.List[hashtable]
    $facts  = New-Object System.Collections.Generic.List[string]

    foreach ($line in [System.IO.File]::ReadAllLines($tsv)) {
        if ($line.StartsWith('##')) { $facts.Add($line); continue }
        $f = $line -split "`t"
        if ($f.Count -ne 9) { continue }

        # Word-level stem matching, not raw substring. Substring matching scored
        # 'already' against 'agents' and buried the real hit; and it could never
        # match 'invoices' (prompt) to 'invoice' (index).
        $score = 0
        $nameWords = @(($f[1].ToLowerInvariant() -split '[-_/\s]') | Where-Object { $_ })
        $trigWords = @(($f[6].ToLowerInvariant() -split '\|') | Where-Object { $_ -and $_ -ne '-' })
        $lpurp = $f[7].ToLowerInvariant()

        # Count the hits per component as well as the total. The weights below
        # (4 / 3 / 1) are hand-picked constants and a bigger lever than the
        # threshold, but nothing can ever tune them from a log that stores only
        # the final score -- 8 could be two name hits or eight purpose brushes,
        # and those argue for opposite changes. Storing n/t/p makes every logged
        # turn REPLAYABLE against any future weighting, offline, with no need to
        # collect again. Cheap to record now, impossible to reconstruct later.
        $nHit = 0; $tHit = 0; $pHit = 0
        foreach ($t in $tokens) {
            $ts = Get-Stem $t

            foreach ($nw in $nameWords) {
                if ((Get-Stem $nw) -eq $ts) { $score += 4; $nHit++; break }
            }
            foreach ($tw in $trigWords) {
                if ((Get-Stem $tw) -eq $ts -or $tw.Contains($ts)) { $score += 3; $tHit++; break }
            }
            if ($lpurp -match "\b$([regex]::Escape($ts))") { $score += 1; $pHit++ }
        }
        $comp = "n${nHit}t${tHit}p${pHit}"

        # 5, not 3: a purpose-only brush is no longer enough. A hit must land on
        # the name or the trigger list.
        if ($score -ge $Threshold) {
            $scored.Add(@{ Score = $score; Kind = $f[0]; Name = $f[1]; Path = $f[2]; Purpose = $f[7]; Comp = $comp })
        }
        elseif ($score -ge 3) {
            # Near misses are the only evidence that could ever justify LOWERING
            # the threshold. Without them the log can answer "was what I said
            # useful" but never "what did I wrongly stay silent about", and a
            # tuner that can only see one direction always tightens.
            $near.Add(@{ Score = $score; Name = $f[1]; Path = $f[2]; Comp = $comp })
        }
    }

    $nearTop = @($near | Sort-Object { -$_.Score } | Select-Object -First 4)
    $top = @($scored | Sort-Object { -$_.Score } | Select-Object -First 4)

    # Logged BEFORE the emission is composed, and on the silent path too. A turn
    # that surfaced nothing is a data point, not an absence of one.
    #
    # -PromptOverride means a test or a manual probe, not a turn Tony took. Those
    # were landing in the live log and inflating it with prompts nobody typed --
    # a scoreboard that counts its own test fixtures is worse than no scoreboard.
    if (-not $PromptOverride) {
        Write-RouterLog -IndexDir $IndexDir -SessionId $sessionId -TranscriptPath $transcript `
                        -Threshold $Threshold -Emitted $top -NearMiss $nearTop -Tokens $tokens
    }

    if ($scored.Count -eq 0) { exit 0 }

    $out = New-Object System.Collections.Generic.List[string]
    $out.Add('[librarian] already in your library:')
    foreach ($r in $top) {
        $p = $r.Purpose
        if ($p.Length -gt 60) { $p = $p.Substring(0, 60) }
        $out.Add("  $($r.Kind) $($r.Name) - $p")
    }

    # Surface a warning fact only when it names something we already matched.
    foreach ($fact in $facts) {
        if (-not ($fact.StartsWith('##STALE') -or $fact.StartsWith('##COLLIDE') -or $fact.StartsWith('##NODESC'))) { continue }
        foreach ($r in $top) {
            if ($fact.Contains($r.Name)) { $out.Add("  $fact"); break }
        }
    }

    # Hard cap. Truncate at a record boundary, never mid-line.
    $text = ''
    foreach ($line in $out) {
        if (($text.Length + $line.Length + 1) -gt 600) { break }
        $text += $line + "`n"
    }

    # A header with no records under it is noise, not information.
    if ($text.Trim() -ne '' -and $text.Trim() -ne '[librarian] already in your library:') {
        Write-Output $text.TrimEnd()
    }
}
catch { }

exit 0
