# Field sanitization and tokenizing for the librarian index.
#
# The index is tab-separated, so no field may ever contain a tab or newline,
# and no field may be empty -- an empty field shifts every later column.

$script:Stopwords = @(
    'the','and','for','with','that','this','from','into','when','what','your','user','users',
    'use','uses','using','asks','wants','needs','skill','skills','claude','also','have','has',
    'them','they','their','then','than','not','but','are','was','were','will','would','should',
    'can','could','onto','over','under','about','after','before','because','been','being',
    'each','more','most','other','some','such','only','same','very','just','like','make','makes',
    # Query filler. Without these, "do I already have something that does X"
    # scores on 'already'/'something'/'does' and buries the one word that matters.
    'already','something','anything','someone','thing','things','does','did','doing','done',
    # 'plan' is a common English word that also appears in subscription-tier
    # memories. "what are the plans for today" scored on it and surfaced Figma's
    # pricing. Stem-matched, so 'plans'/'planning' are covered by this entry.
    'plan','today','tomorrow','yesterday',
    'know','tell','show','find','look','looking','give','want','need','help','get','got',
    'there','here','which','where','whose','whom','how','why','who','any','all','one','two',
    'new','old','good','bad','best','well','see','say','said','let','lets','put','set',
    # Conversational filler. "ok thanks that works" must produce silence, not a
    # match on 'work'. Checked against the STEM too, so plurals are covered.
    'thank','work','okay','yes','yeah','yep','sure','great','nice','cool','perfect',
    'please','sorry','right','fine','done','go','now','then','still','again','next'
)

# Crude singulariser. The index stores 'invoice'; a prompt says 'invoices'.
# Without this the two never match and the query silently finds nothing.
function Get-Stem {
    param([string]$W)
    if ([string]::IsNullOrEmpty($W)) { return $W }
    if ($W.Length -gt 4 -and $W.EndsWith('ies')) { return $W.Substring(0, $W.Length - 3) + 'y' }
    # 'es' drops two chars ONLY after a sibilant (boxes -> box, batches -> batch).
    # Applying it generally turned 'invoices' into 'invoic', which matches
    # nothing in the index -- the exact bug that made the OCR query return one
    # hit instead of three.
    if ($W.Length -gt 4 -and ($W.EndsWith('ches') -or $W.EndsWith('shes') -or
                              $W.EndsWith('sses') -or $W.EndsWith('xes')  -or $W.EndsWith('zes'))) {
        return $W.Substring(0, $W.Length - 2)
    }
    if ($W.Length -gt 3 -and $W.EndsWith('s') -and -not $W.EndsWith('ss')) { return $W.Substring(0, $W.Length - 1) }
    return $W
}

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

    # 3-char minimum, not 4. Tony's domain is dense with three-letter acronyms:
    # OCR, GST, PAN, PDF, API, GAS, NSE, BSE, TDS, ESI, HR. A 4-char floor
    # dropped "OCR" from "does OCR on invoices" and the query found nothing.
    $raw = [regex]::Matches($Text.ToLowerInvariant(), '[a-z0-9][a-z0-9\-]{2,}')
    $seen = New-Object System.Collections.Generic.HashSet[string]
    $out = New-Object System.Collections.Generic.List[string]

    foreach ($m in $raw) {
        $w = $m.Value
        if ($script:Stopwords -contains $w) { continue }
        # Also reject on the stem, so 'works'/'thanks'/'things' are caught by
        # the singular entry rather than needing every inflection listed.
        if ($script:Stopwords -contains (Get-Stem $w)) { continue }
        if ($seen.Add($w)) { $out.Add($w) }
        if ($out.Count -ge $Max) { break }
    }
    return $out.ToArray()
}
