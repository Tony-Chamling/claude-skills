# Parses YAML frontmatter from a markdown file's raw text.
#
# Handles block scalars ('>', '>-', '>+', '|', '|-', '|+'), which a naive
# single-line regex silently truncates to 1-2 characters. Observed on
# app-forge, video-tools and gas-dashboard-builder.
#
# Returns a hashtable of top-level keys. Nested keys are folded into their
# parent's value -- no card needs structured access below the top level.

function Get-Frontmatter {
    param([string]$Text)

    $fm = @{}
    if ([string]::IsNullOrEmpty($Text)) { return $fm }
    if ($Text -notmatch "(?s)^\s*---\r?\n(.*?)\r?\n---") { return $fm }

    $lines = $Matches[1] -split "\r?\n"
    $key = $null
    $buf = New-Object System.Collections.Generic.List[string]

    foreach ($line in $lines) {
        if ($line -match '^([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)$') {
            if ($key) { $fm[$key] = (($buf -join ' ') -replace '\s+', ' ').Trim() }
            $key = $Matches[1]
            $val = $Matches[2].Trim()
            $buf = New-Object System.Collections.Generic.List[string]
            # A bare block-scalar indicator means the value lives on the
            # following indented lines, not on this one.
            if ($val -ne '' -and $val -notmatch '^[>|][-+]?$') { $buf.Add($val) }
        }
        elseif ($key -and $line -match '^[ \t]+\S') {
            $buf.Add($line.Trim())
        }
    }
    if ($key) { $fm[$key] = (($buf -join ' ') -replace '\s+', ' ').Trim() }

    return $fm
}
