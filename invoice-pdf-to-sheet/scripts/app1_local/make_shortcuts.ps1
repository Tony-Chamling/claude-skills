# make_shortcuts.ps1  -  put the two Xtract icons on the Desktop.
# Run it once per PC:  right-click -> "Run with PowerShell"
#   (or)  powershell -ExecutionPolicy Bypass -File make_shortcuts.ps1
# It points the shortcuts at THIS folder, so it works wherever the app lives.

$app     = $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$ws      = New-Object -ComObject WScript.Shell

# make sure the inbox exists so its shortcut opens cleanly before the first run
New-Item -ItemType Directory -Force (Join-Path $app 'inbox') | Out-Null

$run = $ws.CreateShortcut((Join-Path $desktop 'Xtract - Vendor Invoices.lnk'))
$run.TargetPath       = (Join-Path $app 'run.bat')
$run.WorkingDirectory = $app
$run.IconLocation     = (Join-Path $app 'Xtract.ico') + ',0'
$run.Description       = 'Xtract - Vendor Invoice Extractor'
$run.Save()

$inbox = $ws.CreateShortcut((Join-Path $desktop 'Drop bills here (Inbox).lnk'))
$inbox.TargetPath       = (Join-Path $app 'inbox')
$inbox.WorkingDirectory = $app
$inbox.IconLocation     = (Join-Path $app 'Inbox.ico') + ',0'
$inbox.Description       = 'Drop vendor bills (PDFs/photos) here, then run Xtract'
$inbox.Save()

Write-Host "Created 2 desktop shortcuts in $desktop"
