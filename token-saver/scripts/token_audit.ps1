# token_audit.ps1 — report card for a project's token hygiene.
# usage: powershell -ExecutionPolicy Bypass -File token_audit.ps1 -Path <project>
# PowerShell 5.1 compatible. Read-only: changes nothing.
param([string]$Path = ".")

$ErrorActionPreference = "SilentlyContinue"
$Path = (Resolve-Path $Path).Path
$fixes = New-Object System.Collections.ArrayList

function Report([bool]$ok, [string]$good, [string]$bad, [int]$rank) {
    if ($ok) { Write-Host "[ OK ] $good" }
    else {
        Write-Host "[FIX ] $bad"
        [void]$script:fixes.Add(@{ rank = $rank; msg = $bad })
    }
}

Write-Host ""
Write-Host "=== TOKEN AUDIT: $Path ==="
Write-Host ""

# --- 1. CLAUDE.md size (rides along every session, every turn) ---
$cm = Join-Path $Path "CLAUDE.md"
if (Test-Path $cm) {
    $words = ((Get-Content $cm -Raw) -split "\s+" | Where-Object { $_ }).Count
    $tok = [int]($words * 1.3)
    Report ($words -le 300) "CLAUDE.md is lean ($words words, ~$tok tokens)" `
        "CLAUDE.md is bloated: $words words (~$tok tokens in EVERY session) - compress it (recipe #3)" 1
    $raw = Get-Content $cm -Raw
    $hasFrugal = ($raw -match "grep|Grep")
    $hasOutput = ($raw -match "restate|preamble|bullets|minimal prose")
    $missing = @()
    if (-not $hasFrugal) { $missing += "frugality (grep-first, max files)" }
    if (-not $hasOutput) { $missing += "output (terseness, no-restate)" }
    Report ($missing.Count -eq 0) "CLAUDE.md has frugality + output rules" `
        "CLAUDE.md missing rules: $($missing -join ' and ') - paste-in block, recipe #4" 3
} else {
    Write-Host "[ -- ] No CLAUDE.md (fine for small projects; add the frugality block if this project grows)"
}

# --- 2. settings.json: deny rules + read-guard hook ---
$sj = Join-Path $Path ".claude\settings.json"
$deny = $false; $hook = $false
if (Test-Path $sj) {
    $cfg = Get-Content $sj -Raw | ConvertFrom-Json
    if ($cfg.permissions -and $cfg.permissions.deny) { $deny = (@($cfg.permissions.deny).Count -gt 0) }
    if ($cfg.hooks -and $cfg.hooks.PreToolUse) { $hook = $true }
}
Report $deny "permissions.deny rules present" `
    "No permissions.deny rules - .env, node_modules, dist, *.min.js are all readable (recipe #1)" 1
Report $hook "PreToolUse read-guard hook wired" `
    "No read-guard hook - one careless big read can cost ~200K tokens (recipe #2)" 2

# --- 3. Secrets + junk actually present (raises the stakes of #2 above) ---
$envFile = Test-Path (Join-Path $Path ".env")
if ($envFile -and -not $deny) {
    Write-Host "[FIX ] .env file exists and is NOT denied - secrets can enter context"
    [void]$fixes.Add(@{ rank = 1; msg = ".env exists and is not denied - add deny rules (recipe #1)" })
}
$junkNames = @("node_modules", "dist", "build", "coverage", ".venv", "__pycache__", ".next")
$junk = @($junkNames | Where-Object { Test-Path (Join-Path $Path $_) })
if ($junk.Count -gt 0) {
    $tag = "junk folders present: $($junk -join ', ')"
    if ($deny) { Write-Host "[ OK ] $tag (covered by deny rules)" }
    else {
        Write-Host "[FIX ] $tag - readable, deny them (recipe #1)"
        [void]$fixes.Add(@{ rank = 1; msg = "Junk folders readable: $($junk -join ', ') (recipe #1)" })
    }
}

# --- 4. Biggest files (excluding junk + .git) ---
$exclude = "\\node_modules\\|\\\.git\\|\\dist\\|\\build\\|\\coverage\\|\\\.venv\\|\\__pycache__\\|\\\.next\\"
$big = Get-ChildItem $Path -Recurse -File |
    Where-Object { $_.FullName -notmatch $exclude -and $_.Length -gt 100KB } |
    Sort-Object Length -Descending | Select-Object -First 5
if ($big) {
    Write-Host ""
    Write-Host "--- Biggest files (a full read of each costs roughly size/4 in tokens) ---"
    foreach ($f in $big) {
        $kb = [int]($f.Length / 1KB); $t = [int]($f.Length / 4)
        $rel = $f.FullName.Substring($Path.Length + 1)
        Write-Host ("  {0,8} KB  ~{1,7} tokens  {2}" -f $kb, $t, $rel)
    }
    if (-not $hook) { [void]$fixes.Add(@{ rank = 2; msg = "Big files present with no read-guard hook (recipe #2)" }) }
}

# --- 5. Big logs (query via logq.py instead of reading) ---
$logs = Get-ChildItem $Path -Recurse -File -Filter *.log |
    Where-Object { $_.FullName -notmatch $exclude -and $_.Length -gt 100KB }
if ($logs) {
    foreach ($l in $logs) {
        $rel = $l.FullName.Substring($Path.Length + 1)
        Write-Host "[FIX ] big log: $rel ($([int]($l.Length/1KB)) KB) - query with logq.py, never read raw (heavy-data.md)"
    }
    [void]$fixes.Add(@{ rank = 3; msg = "Big log file(s) present - use logq.py pattern (heavy-data.md)" })
}

# --- 6. MCP servers configured per-project ---
$mcp = Join-Path $Path ".mcp.json"
if (Test-Path $mcp) {
    $m = Get-Content $mcp -Raw | ConvertFrom-Json
    $n = 0
    if ($m.mcpServers) { $n = @($m.mcpServers.PSObject.Properties).Count }
    if ($n -gt 0) {
        Write-Host "[ ?? ] .mcp.json has $n server(s) - each unused one costs tokens in EVERY session; review with /context"
    }
}

# --- Summary ---
Write-Host ""
if ($fixes.Count -eq 0) {
    Write-Host "=== VERDICT: clean. Biggest remaining wins are session habits (see session-habits.md). ==="
} else {
    Write-Host "=== TOP FIXES (biggest saving first) ==="
    $i = 1
    foreach ($f in ($fixes | Sort-Object { $_.rank })) {
        Write-Host ("  {0}. {1}" -f $i, $f.msg); $i++
    }
}
Write-Host ""
