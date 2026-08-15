# Runs every test_*.ps1 in this folder in its own process.
# Exits non-zero if any file fails, so it works as a pre-commit gate.

$fail = 0
$files = Get-ChildItem "$PSScriptRoot\test_*.ps1" | Sort-Object Name

foreach ($f in $files) {
    Write-Host "`n=== $($f.Name) ===" -ForegroundColor Cyan
    & powershell -NoProfile -ExecutionPolicy Bypass -File $f.FullName
    if ($LASTEXITCODE -ne 0) { $fail++ }
}

Write-Host ""
if ($fail -gt 0) {
    Write-Host "$fail of $($files.Count) test file(s) FAILED" -ForegroundColor Red
    exit 1
}
Write-Host "All $($files.Count) test file(s) passed" -ForegroundColor Green
exit 0
