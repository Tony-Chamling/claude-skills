# Syncs the master skill repo -> the installed copy (one way).
# Usage: powershell -File sync.ps1        (real run)
#        powershell -File sync.ps1 -DryRun (preview only)
param([switch]$DryRun)
$src = "C:\Users\MIS Lakshman\Downloads\website-studio"
$dst = "C:\Users\MIS Lakshman\.claude\skills\website-studio"
# /MIR mirrors (adds+deletes). Excluded: .git, node_modules (scripts run
# from the master path), _ref shots, docs (specs/plans stay master-only).
$flags = @('/MIR', '/XD', "$src\.git", "$src\scripts\node_modules", "$src\scripts\_ref", "$src\docs", '/NJH', '/NDL', '/NP')
if ($DryRun) { $flags += '/L' }
robocopy $src $dst @flags
if ($LASTEXITCODE -le 7) { Write-Host "sync OK (robocopy code $LASTEXITCODE)"; exit 0 }
else { Write-Host "sync FAILED (robocopy code $LASTEXITCODE)"; exit 1 }
