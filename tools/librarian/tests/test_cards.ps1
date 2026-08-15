$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"
. "$root\lib\Sanitize.ps1"
. "$root\lib\Cards.ps1"

$skills = "C:\Users\MIS Lakshman\.claude\skills"
$mem    = "C:\Users\MIS Lakshman\.claude\projects\C--Users-MIS-Lakshman\memory"

# --- skill card, on the file that broke the naive regex ---
$line = New-Card 'skill' (Get-Item "$skills\app-forge\SKILL.md")
$f = $line -split "`t"
Assert-Equal $f.Count 9 'card has exactly 9 fields'
Assert-Equal $f[0] 'skill' 'field 0 is kind'
Assert-Equal $f[1] 'app-forge' 'field 1 is name'
Assert-GreaterThan $f[7].Length 20 'purpose survives block scalar'
Assert-Match $f[5] '^[0-9a-f]{8}$' 'sha8 is 8 hex chars'
Assert-Match $f[4] '^\d{4}-\d{2}-\d{2}$' 'mtime is yyyy-MM-dd'
Assert-True ($line -notmatch "`r|`n") 'card is single line'

$blank = 0
foreach ($x in $f) { if ($x.Length -eq 0) { $blank++ } }
Assert-Equal $blank 0 'no field is blank'

# --- memory card ---
$line = New-Card 'memory' (Get-Item "$mem\downloads-on-d-drive.md")
$f = $line -split "`t"
Assert-Equal $f.Count 9 'memory card has 9 fields'
Assert-Equal $f[0] 'memory' 'memory kind'
Assert-GreaterThan $f[7].Length 10 'memory purpose from description'

# --- determinism ---
$a = (New-Card 'skill' (Get-Item "$skills\concise\SKILL.md")) -split "`t"
$b = (New-Card 'skill' (Get-Item "$skills\concise\SKILL.md")) -split "`t"
Assert-Equal $a[5] $b[5] 'sha8 is deterministic'

# --- link extraction ---
$links = Get-BodyLinks "See [[deep-solve-skill]] and [[app-forge-skill]] plus ref/guide.md"
Assert-True ($links -contains 'deep-solve-skill') 'wikilink extracted'
Assert-True ($links -contains 'ref/guide.md') 'md path extracted'

# --- a skill with no frontmatter description falls back to first prose ---
Assert-Equal (Get-FirstProse "---`nname: x`n---`n`n# Heading`n`n> quote`n`nReal prose here.") 'Real prose here.' 'first prose skips headings, quotes and frontmatter'

Exit-Tests -MinAssertions 15
