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

# --- navigational boilerplate must not become a purpose --------------------
# Live evidence: 5 of 9 handoff records carried the byte-identical purpose
# "Pick-up file for a fresh Claude session **or a different account**", and
# handoffs are the most-consulted kind in the library.
$bp = "# HANDOFF`n`nPick-up file for a fresh Claude session **or a different account**.`n`nAn offline photo editor that runs from one HTML file.`n"
Assert-Equal (Get-FirstProse $bp) 'An offline photo editor that runs from one HTML file.' 'the pick-up-file sentence is skipped for the real description'

$owner = "# X`n`n**Owner:** Tony Chamling (non-coder).`n`nA daily market news reporter.`n"
Assert-Equal (Get-FirstProse $owner) 'A daily market news reporter.' 'a **Label:** metadata block is not a purpose'

$order = "# X`n`n**Read order:** this file then SETUP.md`n`nGenerates HR offer letters offline.`n"
Assert-Equal (Get-FirstProse $order) 'Generates HR offer letters offline.' 'a read-order block is not a purpose'

# REGRESSION: these files hard-wrap, so rejecting LINE 1 of a boilerplate
# paragraph used to return line 2 -- purposes that were sentence fragments.
$wrapped = "# X`n`nPick-up file for a fresh Claude session, because another`naccount will not have the chat history either.`n`nA family health tracker.`n"
Assert-Equal (Get-FirstProse $wrapped) 'A family health tracker.' 'a wrapped boilerplate paragraph is skipped whole, not line by line'

# Bold prose that merely opens with ** is a real description, not a field.
$bold = "# X`n`n**Standalone daily market-news reporter.** Not part of STOCK Mining.`n"
Assert-Match (Get-FirstProse $bold) 'Standalone daily market-news' 'bold prose is kept'

# If every candidate is boilerplate, boilerplate still beats nothing.
$allbp = "# X`n`nPick-up file for a fresh Claude session.`n`n**Owner:** Tony.`n"
Assert-Match (Get-FirstProse $allbp) 'Pick-up file' 'falls back to boilerplate rather than returning empty'

Exit-Tests -MinAssertions 21
