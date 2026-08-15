$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$scratch = Join-Path $env:TEMP "librarian-route-$PID"
if (Test-Path $scratch) { Remove-Item $scratch -Recurse -Force }
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_index.ps1" -IndexDir $scratch | Out-Null

function Invoke-Route($prompt) {
    return ((& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir $scratch -PromptOverride $prompt) -join "`n")
}

# --- spec section 10 criterion 5: silence when nothing is relevant ---
$o = Invoke-Route "ok thanks"
Assert-Equal $o.Trim() '' 'no output for a prompt with no library nouns'
Assert-Equal $LASTEXITCODE 0 'exits 0 on no match'

# --- real hits ---
$o = Invoke-Route "how does the invoice extractor pull vendor GSTIN into the sheet"
Assert-Match $o 'invoice' 'invoice prompt matches something'
Assert-True ($o.Length -le 600) "invoice emission capped at 600 (was $($o.Length))"

$o = Invoke-Route "I want to build a new stock trading skill for NSE swing trades"
Assert-Match $o 'stock-trading-playbook' 'stock prompt finds the playbook'
Assert-True ($o.Length -le 600) "stock emission capped at 600 (was $($o.Length))"

# --- hostile input must not block or throw ---
$o = Invoke-Route "'; DROP TABLE; `$(rm -rf /) [[``t]] `"quotes`" ***"
Assert-Equal $LASTEXITCODE 0 'exits 0 on hostile input'
Assert-True ($o.Length -le 600) 'hostile input still capped'

# --- a missing index must never break a prompt ---
$o = ((& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir "$scratch\nope" -PromptOverride "invoice extractor vendor") -join "`n")
Assert-Equal $LASTEXITCODE 0 'exits 0 when index missing'
Assert-Equal $o.Trim() '' 'silent when index missing'

Remove-Item $scratch -Recurse -Force
Exit-Tests -MinAssertions 10
