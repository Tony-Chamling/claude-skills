$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"

$skills = "C:\Users\MIS Lakshman\.claude\skills"

# --- plain single-line description ---
$fm = Get-Frontmatter (Get-Content "$skills\india-news-tracker\SKILL.md" -Raw)
Assert-Equal $fm['name'] 'india-news-tracker' 'plain: name parsed'
Assert-GreaterThan $fm['description'].Length 100 'plain: description full length'

# --- folded block scalar '>-' : the bug that returns 2 chars with a naive regex ---
$fm = Get-Frontmatter (Get-Content "$skills\app-forge\SKILL.md" -Raw)
Assert-Equal $fm['name'] 'app-forge' 'folded >-: name parsed'
Assert-GreaterThan $fm['description'].Length 300 'folded >-: description joined across lines'
Assert-Match $fm['description'] 'single-file HTML tools' 'folded >-: later line included'

# --- literal block scalar '|' ---
$fm = Get-Frontmatter (Get-Content "$skills\video-tools\SKILL.md" -Raw)
Assert-GreaterThan $fm['description'].Length 300 'literal |: description joined'
Assert-Match $fm['description'] 'auto-editor' 'literal |: later line included'

# --- folded block scalar '>' ---
$fm = Get-Frontmatter (Get-Content "$skills\gas-dashboard-builder\SKILL.md" -Raw)
Assert-GreaterThan $fm['description'].Length 300 'folded >: description joined'

# --- no frontmatter at all returns empty, does not throw ---
$fm = Get-Frontmatter "# Just a heading`n`nSome text."
Assert-Equal $fm.Count 0 'no frontmatter: empty hashtable'

# --- null / empty input does not throw ---
$fm = Get-Frontmatter $null
Assert-Equal $fm.Count 0 'null input: empty hashtable'

Exit-Tests -MinAssertions 10
