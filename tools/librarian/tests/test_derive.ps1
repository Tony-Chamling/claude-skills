$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Derive.ps1"

# NOT named 'R' -- that is a built-in alias for Invoke-History and silently
# hijacks the call.
function New-TestRecord($kind, $name, $path, $mtime, $triggers, $links) {
    return (@($kind, $name, $path, '1.0', $mtime, 'aabbccdd', $triggers, 'purpose text', $links) -join "`t")
}

$recs = New-Object System.Collections.Generic.List[string]
# two skills sharing 3 triggers -> COLLIDE
$recs.Add((New-TestRecord 'skill' 'alpha-tool' 'C:\a\SKILL.md' '2026-01-01' 'invoice|extract|sheet|vendor' '-'))
$recs.Add((New-TestRecord 'skill' 'beta-tool'  'C:\b\SKILL.md' '2026-01-01' 'invoice|extract|sheet|photo'  '-'))
# only 2 shared -> no COLLIDE
$recs.Add((New-TestRecord 'skill' 'gamma-tool' 'C:\c\SKILL.md' '2026-01-01' 'invoice|extract|weather'      '-'))
# handoff older than its repo's last commit -> STALE
$recs.Add((New-TestRecord 'handoff' 'demo/HANDOFF' 'C:\Users\MIS Lakshman\demo\HANDOFF.md' '2026-01-01' 'demo' '-'))
$recs.Add((New-TestRecord 'repo' 'demo' 'C:\Users\MIS Lakshman\demo' '2026-08-01' 'demo' 'origin'))
# handoff in a folder with no repo card at all -> STALE with the no-undo marker
$recs.Add((New-TestRecord 'handoff' 'loose/HANDOFF' 'C:\Users\MIS Lakshman\loose\HANDOFF.md' '2026-01-01' 'loose' '-'))
# memory pointing at a slug that names no record -> forward reference, TODOLINK
$recs.Add((New-TestRecord 'memory' 'note-one' 'C:\m\note-one.md' '2026-01-01' 'note' 'ghost-memory'))
# a path-shaped link resolving nowhere on disk -> a genuine ORPHAN
$recs.Add((New-TestRecord 'memory' 'note-two' 'C:\m\note-two.md' '2026-01-01' 'note' 'ghost/missing-doc-xyzzy.md'))
# REGRESSION: a repo card's Path is a DIRECTORY, not a file. A blanket
# Split-Path -Parent probed one level too high and flagged all 25 repo links --
# links Cards.ps1 only records after Test-Path already proved they exist.
$recs.Add((New-TestRecord 'repo' 'librarian-selftest' $root '2026-08-01' 'self' 'HANDOFF.md'))

$d = Get-DerivedFacts $recs
$s = $d -join "`n"

Assert-Match $s "##COLLIDE`talpha-tool`tbeta-tool" 'collision found for 3 shared triggers'
Assert-True ($s -notmatch 'gamma-tool') 'no collision at 2 shared triggers'
Assert-Match $s '##STALE\tC:\\Users\\MIS Lakshman\\demo\\HANDOFF\.md' 'stale handoff found'
Assert-Match $s 'NOT-A-REPO-no-undo' 'handoff outside any repo is flagged'
Assert-Match $s "##TODOLINK`tnote-one`tghost-memory" 'forward wikilink is a TODO, not breakage'
Assert-True ($s -notmatch "##ORPHAN`tnote-one") 'forward wikilink is not counted as an orphan'
Assert-Match $s "##ORPHAN`tnote-two`tghost/missing-doc-xyzzy\.md" 'a path-shaped dead link is still an orphan'
Assert-True ($s -notmatch 'librarian-selftest') 'repo link resolving inside the repo dir is not an orphan'
Assert-Match $s "##NODESC`tindia-news-tracker" 'seeded nodesc list emitted'
Assert-True ($d.Count -le 200) 'derived facts capped at 200'

$notPrefixed = 0
foreach ($line in $d) { if (-not $line.StartsWith('##')) { $notPrefixed++ } }
Assert-Equal $notPrefixed 0 'every derived line is ## prefixed'

# a record older than its repo but NOT a handoff must not be flagged stale
Assert-True (($d | Where-Object { $_ -match '##STALE' }).Count -eq 2) 'only the two handoffs are stale'

Exit-Tests -MinAssertions 12
