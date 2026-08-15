# Field sanitization and tokenizing for the librarian index.
#
# The index is tab-separated, so no field may ever contain a tab or newline,
# and no field may be empty -- an empty field shifts every later column.

$script:Stopwords = @(
    'the','and','for','with','that','this','from','into','when','what','your','user','users',
    'use','uses','using','asks','wants','needs','skill','skills','claude','also','have','has',
    'them','they','their','then','than','not','but','are','was','were','will','would','should',
    'can','could','onto','over','under','about','after','before','because','been','being',
    'each','more','most','other','some','such','only','same','very','just','like','make','makes'
)

function ConvertTo-Field {
    param([string]$Value, [int]$MaxLen = 140)

    if ([string]::IsNullOrWhiteSpace($Value)) { return '-' }
    $v = $Value -replace "[`t`r`n]", ' '
    $v = ($v -replace '\s+', ' ').Trim()
    if ($v.Length -eq 0) { return '-' }
    if ($v.Length -gt $MaxLen) { $v = $v.Substring(0, $MaxLen) }
    return $v
}

function Get-Tokens {
    param([string]$Text, [int]$Max = 12)

    if ([string]::IsNullOrWhiteSpace($Text)) { return @() }

    $raw = [regex]::Matches($Text.ToLowerInvariant(), '[a-z0-9][a-z0-9\-]{3,}')
    $seen = New-Object System.Collections.Generic.HashSet[string]
    $out = New-Object System.Collections.Generic.List[string]

    foreach ($m in $raw) {
        $w = $m.Value
        if ($script:Stopwords -contains $w) { continue }
        if ($seen.Add($w)) { $out.Add($w) }
        if ($out.Count -ge $Max) { break }
    }
    return $out.ToArray()
}
