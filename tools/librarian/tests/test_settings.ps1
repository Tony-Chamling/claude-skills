$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"

$s = Get-Content "C:\Users\MIS Lakshman\.claude\settings.json" -Raw | ConvertFrom-Json

# --- existing configuration must survive untouched ---
Assert-True ($null -ne $s.statusLine) 'statusLine preserved'
Assert-True ($null -ne $s.enabledPlugins) 'enabledPlugins preserved'
Assert-True ($null -ne $s.extraKnownMarketplaces) 'extraKnownMarketplaces preserved'

$ss = @($s.hooks.SessionStart)
$tokenSaver = @($ss | Where-Object { ($_ | ConvertTo-Json -Depth 6) -match 'lite_check' })
Assert-Equal $tokenSaver.Count 1 'token-saver SessionStart hook preserved'

# --- new wiring ---
$libStart = @($ss | Where-Object { ($_ | ConvertTo-Json -Depth 6) -match 'build_index' })
Assert-Equal $libStart.Count 1 'librarian SessionStart hook present'

# @($missingProperty) is @($null) -- Count 1, not 0. Filter nulls or this
# assertion passes before the hook exists.
$ups = @($s.hooks.UserPromptSubmit | Where-Object { $null -ne $_ })
Assert-Equal $ups.Count 1 'UserPromptSubmit hook present'
Assert-Match ($ups | ConvertTo-Json -Depth 6) 'route\.ps1' 'UserPromptSubmit points at route.ps1'

# --- the scripts the hooks name must actually exist ---
Assert-True (Test-Path "$root\build_index.ps1") 'build_index.ps1 exists at the wired path'
Assert-True (Test-Path "$root\route.ps1") 'route.ps1 exists at the wired path'

# --- backup exists, so this is reversible ---
Assert-True (Test-Path "C:\Users\MIS Lakshman\.claude\settings.json.bak-before-librarian") 'pre-change backup exists'

Exit-Tests -MinAssertions 10
