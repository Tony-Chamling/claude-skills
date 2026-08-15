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

    $prompt = $PromptOverride
    if (-not $prompt) {
        $raw = [Console]::In.ReadToEnd()
        if ($raw) {
            $obj = $raw | ConvertFrom-Json
            $prompt = $obj.prompt
        }
    }
    if ([string]::IsNullOrWhiteSpace($prompt)) { exit 0 }

    $tsv = Join-Path $IndexDir 'library.tsv'
    if (-not (Test-Path $tsv)) { exit 0 }

    $tokens = Get-Tokens $prompt 10
    if ($tokens.Count -lt 2) { exit 0 }

    $scored = New-Object System.Collections.Generic.List[hashtable]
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

        foreach ($t in $tokens) {
            $ts = Get-Stem $t

            foreach ($nw in $nameWords) {
                if ((Get-Stem $nw) -eq $ts) { $score += 4; break }
            }
            foreach ($tw in $trigWords) {
                if ((Get-Stem $tw) -eq $ts -or $tw.Contains($ts)) { $score += 3; break }
            }
            if ($lpurp -match "\b$([regex]::Escape($ts))") { $score += 1 }
        }

        # 5, not 3: a purpose-only brush is no longer enough. A hit must land on
        # the name or the trigger list.
        if ($score -ge 5) {
            $scored.Add(@{ Score = $score; Kind = $f[0]; Name = $f[1]; Path = $f[2]; Purpose = $f[7] })
        }
    }
    if ($scored.Count -eq 0) { exit 0 }

    $top = @($scored | Sort-Object { -$_.Score } | Select-Object -First 4)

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
