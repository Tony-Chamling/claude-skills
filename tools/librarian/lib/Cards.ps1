# Builds one TSV index record ("card") per knowledge unit.
#
# Record schema (9 tab-separated fields):
#   kind  name  path  kb  mtime  sha8  triggers  purpose  links
#
# Requires Frontmatter.ps1 and Sanitize.ps1 to be dot-sourced first.

function Get-Sha8 {
    param([string]$Path)

    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.IO.File]::ReadAllBytes($Path)
        $hash = $sha.ComputeHash($bytes)
        return ([System.BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant().Substring(0, 8)
    } finally {
        $sha.Dispose()
    }
}

# Filenames that name a TYPE of file rather than a specific target. Skills
# mention these constantly in prose ("update CLAUDE.md", "write a HANDOFF.md"),
# and treating them as links produced most of a 135-orphan false positive run.
$script:GenericFilenames = @(
    'CLAUDE.md', 'AGENTS.md', 'HANDOFF.md', 'README.md', 'SKILL.md',
    'GEMINI.md', 'MEMORY.md', 'CHANGELOG.md', 'LICENSE.md', 'CONTRIBUTING.md'
)

# Rejects what is prose rather than a pointer. The [[...]] branch previously had
# NO filter of any kind, so vault notes explaining wikilink syntax contributed
# 'links', 'wikilinks' and 'Note Name' as real links.
function Test-LinkCandidate {
    param([string]$Value)

    if ([string]::IsNullOrWhiteSpace($Value)) { return $false }
    if ($Value.Length -gt 80) { return $false }        # prose, not a path
    if ($Value -match '\s') { return $false }          # 'Note Name', sentences
    if ($Value -match '^[\-\.]') { return $false }     # '-design.md' fragments
    if ($Value -match '[`"''*|<>]') { return $false }  # markdown/code punctuation

    # A bare single word carries no separator: 'links', 'wikilinks'. Those are
    # placeholders in prose ABOUT linking, never targets. Real ones have a dot,
    # slash or hyphen -- 'feel-store', 'Welcome.md', 'reference/foo.md'.
    if ($Value -notmatch '[\./\\\-]') { return $false }

    return $true
}

function Get-BodyLinks {
    param([string]$Text, [int]$Max = 10)

    $out = New-Object System.Collections.Generic.List[string]
    if ([string]::IsNullOrEmpty($Text)) { return $out.ToArray() }

    foreach ($m in [regex]::Matches($Text, '\[\[([^\]\|]+)')) {
        if ($out.Count -ge $Max) { break }
        $v = $m.Groups[1].Value.Trim()
        if (-not (Test-LinkCandidate $v)) { continue }
        if (-not $out.Contains($v)) { $out.Add($v) }
    }
    # Segment count is bounded. Without {0,6} the leading [\w\-\.]+ walks backward
    # through dots and word chars and swallows surrounding prose -- one memory
    # produced a 140-char "link" of pure body text.
    foreach ($m in [regex]::Matches($Text, '(?<![\w/\\])([\w\-\.]+(?:[/\\][\w\-\.]+){0,6}\.md)')) {
        if ($out.Count -ge $Max) { break }
        $v = $m.Groups[1].Value.Trim()
        if (-not (Test-LinkCandidate $v)) { continue }
        if ($script:GenericFilenames -contains (Split-Path $v -Leaf)) { continue }
        if (-not $out.Contains($v)) { $out.Add($v) }
    }
    return $out.ToArray()
}

# Tony's HANDOFF convention opens every file with the same navigational sentence,
# so the first prose line describes the GENRE of the document, not its subject.
# Measured on the live index: 5 of 9 handoff records carried the byte-identical
# purpose "Pick-up file for a fresh Claude session **or a different account**",
# and handoffs are the most-consulted kind in the library. The router printed
# that line back at him, and the agent had to open the file to learn anything --
# which is the exact cost this tool exists to remove.
#
# These patterns match sentences ABOUT the document. Keep them narrow: a line
# wrongly rejected here silently costs a record its description.
$script:BoilerplateProse = @(
    'pick-?up file'
    '^read (this|it) first'
    'read\s+`?HANDOFF'
    'assume(s)? (no|you have no) (prior|memory|previous)'
    'no memory of previous'
    'resuming work'
    'stands? alone'
    'if you are a fresh (claude )?session'
    # A short bolded label followed by a colon is a metadata FIELD, not a
    # description: "**Owner:** Tony Chamling", "**Read order:** this file -> ...",
    # "**Folder:** C:\...". Five handoffs opened with an identical Owner block.
    # The length bound keeps it off real prose that merely starts bold, e.g.
    # "**Standalone daily market-news reporter. Not part of STOCK Mining ...".
    '^\*\*[A-Za-z][A-Za-z /-]{0,20}:\*\*'
)

function Test-BoilerplateProse {
    param([string]$Line)
    foreach ($p in $script:BoilerplateProse) {
        if ($Line -match $p) { return $true }
    }
    return $false
}

function Get-FirstProse {
    param([string]$Text, [int]$MaxLen = 140, [switch]$AllowBoilerplate)

    if ([string]::IsNullOrEmpty($Text)) { return '-' }

    # PARAGRAPHS, not lines. These files hard-wrap at ~80 columns, so rejecting
    # "line 1" of a boilerplate paragraph used to hand back line 2 -- purposes
    # like "chat history, because another account will not have either." A
    # sentence fragment is worse than the boilerplate it replaced.
    $inFrontmatter = $false
    $seenFirstFence = $false
    $inFence = $false
    $fallback = $null
    $checked = 0
    $para = New-Object System.Collections.Generic.List[string]

    $lines = @($Text -split "\r?\n")
    for ($i = 0; $i -le $lines.Count; $i++) {
        $t = if ($i -lt $lines.Count) { $lines[$i].Trim() } else { '' }
        $isBreak = $false

        if ($i -ge $lines.Count) { $isBreak = $true }
        elseif ($t -eq '---') {
            if (-not $seenFirstFence) { $seenFirstFence = $true; $inFrontmatter = $true }
            elseif ($inFrontmatter) { $inFrontmatter = $false }
            $isBreak = $true
        }
        elseif ($inFrontmatter) { continue }
        elseif ($t.StartsWith('```')) { $inFence = -not $inFence; $isBreak = $true }
        elseif ($inFence) { continue }
        elseif ($t -eq '' -or $t.StartsWith('#') -or $t.StartsWith('>')) { $isBreak = $true }

        if (-not $isBreak) { $para.Add($t); continue }
        if ($para.Count -eq 0) { continue }

        $joined = ($para -join ' ')
        $para.Clear()
        $val = ConvertTo-Field $joined $MaxLen
        if ($AllowBoilerplate) { return $val }

        # Keep the first paragraph whatever it is: if every candidate turns out
        # to be navigational, boilerplate still beats no purpose at all.
        if (-not $fallback) { $fallback = $val }
        if (-not (Test-BoilerplateProse $joined)) { return $val }

        # Bounded scan. Walking a 300-line HANDOFF hunting for a sentence that
        # is not about itself would eventually pick up unrelated body text.
        $checked++
        if ($checked -ge 5) { break }
    }

    if ($fallback) { return $fallback }
    return '-'
}

function New-Card {
    param([string]$Kind, [System.IO.FileInfo]$File)

    $text = [System.IO.File]::ReadAllText($File.FullName)
    $fm   = Get-Frontmatter $text

    # --- name ---
    $name = $null
    if ($fm.ContainsKey('name') -and $fm['name']) { $name = $fm['name'] }
    if (-not $name) {
        if ($File.Name -eq 'SKILL.md') { $name = $File.Directory.Name }
        elseif ($File.Name -eq 'HANDOFF.md' -or $File.Name -eq 'CLAUDE.md') { $name = "$($File.Directory.Name)/$($File.BaseName)" }
        else { $name = $File.BaseName }
    }

    # --- purpose ---
    if ($fm.ContainsKey('description') -and $fm['description']) {
        $purpose = ConvertTo-Field $fm['description'] 140
    } else {
        $purpose = Get-FirstProse $text 140
    }

    # --- triggers ---
    if ($Kind -eq 'handoff' -or $Kind -eq 'claudemd') {
        $heads = (([regex]::Matches($text, '(?m)^##\s+(.+)$') | Select-Object -First 8 | ForEach-Object { $_.Groups[1].Value }) -join ' ')
        $triggerSrc = "$name $heads"
    } else {
        $triggerSrc = "$name $purpose"
    }

    $fields = @(
        $Kind
        (ConvertTo-Field $name 60)
        (ConvertTo-Field $File.FullName 260)
        ([math]::Round($File.Length / 1KB, 1)).ToString()
        $File.LastWriteTime.ToString('yyyy-MM-dd')
        (Get-Sha8 $File.FullName)
        (ConvertTo-Field ((Get-Tokens $triggerSrc 8) -join '|') 140)
        $purpose
        (ConvertTo-Field ((Get-BodyLinks $text 4) -join '|') 140)
    )
    return ($fields -join "`t")
}

# Repos that must never enter the index.
# OpenMontage is a clone of calesthio/OpenMontage: 10,828 files / 489 MB,
# 95% of every file across all repos, and it must never be pushed to.
$script:ExcludedRepos = @('OpenMontage')

# Returns the first 8 chars of the repo's HEAD commit sha by reading files
# directly. Two `git` process spawns cost ~367ms per repo (measured); two file
# reads cost under a millisecond. This is what makes warm rebuilds cheap.
function Get-RepoHeadSha {
    param([string]$RepoPath)

    try {
        $gitDir = Join-Path $RepoPath '.git'
        if (-not (Test-Path $gitDir)) { return '00000000' }

        $headFile = Join-Path $gitDir 'HEAD'
        if (-not (Test-Path $headFile)) { return '00000000' }
        $head = ([System.IO.File]::ReadAllText($headFile)).Trim()

        # Detached HEAD: the file holds the sha directly.
        if ($head -match '^[0-9a-f]{40}$') { return $head.Substring(0, 8) }

        if ($head -match '^ref:\s*(.+)$') {
            $refName = $Matches[1].Trim()
            $refPath = Join-Path $gitDir ($refName -replace '/', '\')
            if (Test-Path $refPath) {
                $sha = ([System.IO.File]::ReadAllText($refPath)).Trim()
                if ($sha.Length -ge 8) { return $sha.Substring(0, 8) }
            }
            # Loose ref absent: the ref is packed.
            $packed = Join-Path $gitDir 'packed-refs'
            if (Test-Path $packed) {
                $escaped = [regex]::Escape($refName)
                foreach ($l in [System.IO.File]::ReadAllLines($packed)) {
                    if ($l -match "^([0-9a-f]{40})\s+$escaped`$") { return $Matches[1].Substring(0, 8) }
                }
            }
        }
        return '00000000'
    } catch {
        return '00000000'
    }
}

function New-RepoCard {
    param([System.IO.DirectoryInfo]$Dir)

    if ($script:ExcludedRepos -contains $Dir.Name) { return $null }

    # Native exe stderr must not become a terminating error here.
    $prevEA = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $remote = $null
    $last = $null
    Push-Location $Dir.FullName
    try {
        try { $remote = (& git config --get remote.origin.url | Select-Object -First 1) } catch { $remote = $null }
        try { $last   = (& git log -1 --format=%cd --date=short | Select-Object -First 1) } catch { $last = $null }
    } finally {
        Pop-Location
        $ErrorActionPreference = $prevEA
    }

    if ([string]::IsNullOrWhiteSpace($remote)) { $remote = 'NO-REMOTE' }
    if ([string]::IsNullOrWhiteSpace($last))   { $last = '1970-01-01' }

    $topDirs = ((Get-ChildItem $Dir.FullName -Directory -ErrorAction SilentlyContinue |
                 Where-Object { $_.Name -notmatch '^\.git$|^node_modules$' } |
                 Select-Object -First 8 -ExpandProperty Name) -join ' ')

    # README first, then HANDOFF.md, then CLAUDE.md. Looking at README alone left
    # 10 of 15 repos with an empty purpose, because Tony's own convention is
    # HANDOFF.md at the root with CLAUDE.md pointing at it -- a README is the one
    # file that convention does NOT guarantee. The indexer was searching for the
    # wrong artefact and reporting his repos as undescribed.
    $purpose = '-'
    foreach ($cand in @('README*', 'HANDOFF.md', 'CLAUDE.md')) {
        $doc = Get-ChildItem $Dir.FullName -File -Filter $cand -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $doc) { continue }
        $p = Get-FirstProse ([System.IO.File]::ReadAllText($doc.FullName)) 140
        # Get-FirstProse returns '-' when a file opens with nothing but headings
        # or a table, which several of these do.
        if ($p -and $p -ne '-' -and $p.Trim().Length -ge 15) { $purpose = $p; break }
    }

    $links = New-Object System.Collections.Generic.List[string]
    $links.Add($remote)
    foreach ($n in @('HANDOFF.md', 'CLAUDE.md', 'README.md', 'index.html', 'package.json', 'Code.gs')) {
        if (Test-Path (Join-Path $Dir.FullName $n)) { $links.Add($n) }
    }

    $fields = @(
        'repo'
        (ConvertTo-Field $Dir.Name 60)
        (ConvertTo-Field $Dir.FullName 260)
        '0'
        $last                                   # last COMMIT date -- what ##STALE compares against
        (Get-RepoHeadSha $Dir.FullName)         # HEAD sha -- drives repo-card reuse on warm builds
        (ConvertTo-Field ((Get-Tokens "$($Dir.Name) $topDirs $purpose" 8) -join '|') 140)
        $purpose
        (ConvertTo-Field ($links -join '|') 160)
    )
    return ($fields -join "`t")
}
