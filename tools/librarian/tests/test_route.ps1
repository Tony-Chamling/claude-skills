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

# REGRESSION: 'works' stemmed to 'work' and scored against real records.
foreach ($chat in @("ok thanks that works", "yes perfect", "great, go ahead", "sure sounds good")) {
    Assert-Equal (Invoke-Route $chat).Trim() '' "conversational filler stays silent: '$chat'"
}

# --- real hits ---
$o = Invoke-Route "how does the invoice extractor pull vendor GSTIN into the sheet"
Assert-Match $o 'invoice' 'invoice prompt matches something'
Assert-True ($o.Length -le 600) "invoice emission capped at 600 (was $($o.Length))"

$o = Invoke-Route "I want to build a new stock trading skill for NSE swing trades"
Assert-Match $o 'stock-trading-playbook' 'stock prompt finds the playbook'
Assert-True ($o.Length -le 600) "stock emission capped at 600 (was $($o.Length))"

# --- REGRESSION 2026-08-15: this exact prompt returned writing-for-agents,
#     dispatching-parallel-agents and subagent-driven-development. 'OCR' was
#     dropped by a 4-char token floor and 'invoices' never matched 'invoice'. ---
$o = Invoke-Route "do I already have something that does OCR on invoices?"
Assert-Match $o 'invoice' 'OCR-on-invoices prompt finds an invoice skill'
Assert-True ($o -notmatch 'dispatching-parallel-agents') 'no longer surfaces unrelated agent skills'
Assert-True ($o -notmatch 'writing-for-agents') 'no longer surfaces writing-for-agents'
Assert-True ($o.Length -le 600) 'OCR emission capped at 600'

# --- three-letter acronyms must survive tokenizing ---
. "$root\lib\Sanitize.ps1"
Assert-True ((Get-Tokens "does OCR on invoices" 10) -contains 'ocr') 'OCR survives tokenization'
Assert-Equal (Get-Stem 'invoices') 'invoice' 'invoices stems to invoice'
Assert-Equal (Get-Stem 'skills') 'skill' 'skills stems to skill'

# --- hostile input must not block or throw ---
$o = Invoke-Route "'; DROP TABLE; `$(rm -rf /) [[``t]] `"quotes`" ***"
Assert-Equal $LASTEXITCODE 0 'exits 0 on hostile input'
Assert-True ($o.Length -le 600) 'hostile input still capped'

# --- a missing index must never break a prompt ---
$o = ((& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\route.ps1" -IndexDir "$scratch\nope" -PromptOverride "invoice extractor vendor") -join "`n")
Assert-Equal $LASTEXITCODE 0 'exits 0 when index missing'
Assert-Equal $o.Trim() '' 'silent when index missing'

Remove-Item $scratch -Recurse -Force
Exit-Tests -MinAssertions 21
