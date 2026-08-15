$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Sanitize.ps1"

# --- ConvertTo-Field: the TSV integrity guarantees ---
Assert-Equal (ConvertTo-Field "a`tb" 100) 'a b' 'tab becomes space'
Assert-Equal (ConvertTo-Field "a`r`nb" 100) 'a b' 'CRLF becomes space'
Assert-Equal (ConvertTo-Field "a    b" 100) 'a b' 'runs collapse'
Assert-Equal (ConvertTo-Field "" 100) '-' 'empty becomes dash'
Assert-Equal (ConvertTo-Field $null 100) '-' 'null becomes dash'
Assert-Equal (ConvertTo-Field "abcdefghij" 5) 'abcde' 'truncates to MaxLen'
Assert-True ((ConvertTo-Field "x`ty" 100) -notmatch "`t") 'no tab survives'

# --- Get-Tokens ---
$t = Get-Tokens "Build a Google Apps Script dashboard for the sheet" 12
Assert-True ($t -contains 'google') 'token lowercased'
Assert-True ($t -contains 'dashboard') 'content word kept'
Assert-True ($t -notcontains 'the') 'stopword dropped'
Assert-True ($t -notcontains 'for') 'short word dropped'
Assert-Equal ((Get-Tokens "sheet sheet sheet" 12).Count) 1 'deduped'
Assert-True ((Get-Tokens "alpha beta gamma delta epsilon" 2).Count -le 2) 'respects Max'

Exit-Tests -MinAssertions 13
