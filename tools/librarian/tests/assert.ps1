# Dot-sourced into each test script, so this sets the CALLER's preference.
# Without it a missing function is a non-terminating error and assertions can
# pass vacuously against $null -- a green suite over absent code.
$ErrorActionPreference = 'Stop'
$Error.Clear()

$script:Failures = 0
$script:Passed = 0

function Assert-True($Condition, $Message) {
    if ($Condition) { $script:Passed++; Write-Host "  PASS  $Message" -ForegroundColor Green }
    else { $script:Failures++; Write-Host "  FAIL  $Message" -ForegroundColor Red }
}

function Assert-Equal($Actual, $Expected, $Message) {
    Assert-True ($Actual -eq $Expected) "$Message (got '$Actual', expected '$Expected')"
}

function Assert-GreaterThan($Actual, $Floor, $Message) {
    Assert-True ($Actual -gt $Floor) "$Message (got $Actual, need > $Floor)"
}

function Assert-Match($Actual, $Pattern, $Message) {
    Assert-True ($Actual -match $Pattern) "$Message (pattern '$Pattern')"
}

function Exit-Tests {
    param([int]$MinAssertions = 1)
    # A suite that ran fewer assertions than expected did not really pass.
    if ($script:Passed + $script:Failures -lt $MinAssertions) {
        Write-Host "`nONLY $($script:Passed + $script:Failures) assertions ran, expected at least $MinAssertions -- suite aborted early" -ForegroundColor Red
        exit 1
    }
    if ($Error.Count -gt 0) {
        Write-Host "`n$($Error.Count) unhandled error(s) during run:" -ForegroundColor Red
        Write-Host "  $($Error[0])" -ForegroundColor Red
        exit 1
    }
    if ($script:Failures -gt 0) {
        Write-Host "`n$script:Failures FAILED, $script:Passed passed" -ForegroundColor Red
        exit 1
    }
    Write-Host "`nAll $script:Passed passed" -ForegroundColor Green
    exit 0
}
