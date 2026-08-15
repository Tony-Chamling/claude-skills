$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"
. "$root\lib\Sanitize.ps1"
. "$root\lib\Cards.ps1"

# --- a normal repo with a remote and a HANDOFF ---
$line = New-RepoCard (Get-Item "C:\Users\MIS Lakshman\market-tracker")
$f = $line -split "`t"
Assert-Equal $f.Count 9 'repo card has 9 fields'
Assert-Equal $f[0] 'repo' 'kind is repo'
Assert-Equal $f[1] 'market-tracker' 'repo name'
Assert-Match $f[4] '^\d{4}-\d{2}-\d{2}$' 'mtime is last commit date'
Assert-Match $f[8] 'HANDOFF\.md' 'links include HANDOFF pointer'
Assert-Match $f[8] 'github\.com' 'links include git remote'

$blank = 0
foreach ($x in $f) { if ($x.Length -eq 0) { $blank++ } }
Assert-Equal $blank 0 'no repo field is blank'

# --- market-news: CLAUDE.md claims this repo has no remote. It does, as of
#     2026-08-15: https://github.com/Tony-Chamling/market-news.git
#     Asserting the real value so the index and the docs stay honest. ---
$line = New-RepoCard (Get-Item "C:\Users\MIS Lakshman\market-news")
$f = $line -split "`t"
Assert-Equal $f[1] 'market-news' 'market-news is carded'
Assert-Match $f[8] 'github\.com/Tony-Chamling/market-news' 'market-news DOES have a remote (CLAUDE.md says otherwise)'

# --- the NO-REMOTE code path, against a synthetic repo so this test never
#     depends on the live state of a real one ---
$tmp = Join-Path $env:TEMP "librarian-noremote-$PID"
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
New-Item -ItemType Directory -Path $tmp -Force | Out-Null
$prevEA = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
Push-Location $tmp
try {
    & git init -q | Out-Null
    & git -c user.email=test@test -c user.name=test commit -q --allow-empty -m init | Out-Null
} finally {
    Pop-Location
    $ErrorActionPreference = $prevEA
}
$f = (New-RepoCard (Get-Item $tmp)) -split "`t"
Assert-Match $f[8] 'NO-REMOTE' 'missing remote is recorded explicitly'
Remove-Item $tmp -Recurse -Force

# --- the landmine: 10,828 files of someone else's code ---
Assert-True ($null -eq (New-RepoCard (Get-Item "C:\Users\MIS Lakshman\OpenMontage"))) 'OpenMontage returns null'

Exit-Tests -MinAssertions 11
