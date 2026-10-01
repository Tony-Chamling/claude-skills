# lite_check.ps1 — token-saver's once-per-session hygiene check (SessionStart hook).
# Runs ONE rotating check per session in recipe order (1>2>3>...), then loops.
# Add a new check: append its name to $checks and a matching switch branch — it joins the loop automatically.
# Prints NOTHING when clean (zero context cost); one short line when a fix is worth offering.
$ErrorActionPreference = "SilentlyContinue"

$proj = $env:CLAUDE_PROJECT_DIR
if (-not $proj) { $proj = (Get-Location).Path }
$stateFile = Join-Path $env:USERPROFILE ".claude\token-saver-state.json"
$sjPath = Join-Path $proj ".claude\settings.json"
$sjRaw = ""
$sj = $null
if (Test-Path $sjPath) {
    $sjRaw = Get-Content $sjPath -Raw
    try { $sj = $sjRaw | ConvertFrom-Json } catch {}
}

# --- always-on safety check (every session): hook wired but guard script missing = ALL reads blocked ---
if ($sjRaw -match "big_read_guard" -and -not (Test-Path (Join-Path $proj ".claude\hooks\big_read_guard.py"))) {
    Write-Output "[token-saver] URGENT: read-guard hook is wired in .claude\settings.json but .claude\hooks\big_read_guard.py is missing - every Read in this project will be blocked. Offer to copy the script in (token-saver recipe #2) or unwire the hook."
}

# --- rotating checks, recipe order ---
$checks = @("deny-rules", "read-guard", "claudemd-bloat", "claudemd-rules", "big-logs", "global-claudemd")

# The home folder is not a project: project checks would scan the whole profile
# (50K+ files) and give advice that doesn't apply there. Only the global-CLAUDE.md
# check is meaningful at home; the rotation pointer is preserved for real projects.
$atHome = ($proj.TrimEnd('\') -ieq $env:USERPROFILE.TrimEnd('\'))

$idx = 0
if ($atHome) {
    $name = "global-claudemd"
} else {
    if (Test-Path $stateFile) {
        try {
            $st = Get-Content $stateFile -Raw | ConvertFrom-Json
            if ($st.idx -ge 0) { $idx = [int]$st.idx % $checks.Count }
        } catch {}
    }
    $name = $checks[$idx]
    @{ idx = ($idx + 1) % $checks.Count; last = $name; when = (Get-Date -Format s) } |
        ConvertTo-Json -Compress | Set-Content $stateFile -Encoding utf8
}

$junkPath = "\\node_modules\\|\\\.git\\|\\dist\\|\\build\\|\\coverage\\|\\\.venv\\|\\__pycache__\\"
$msg = $null
switch ($name) {
    "deny-rules" {
        $deny = $false
        if ($sj -and $sj.permissions -and $sj.permissions.deny) { $deny = (@($sj.permissions.deny).Count -gt 0) }
        if (-not $deny) {
            $risky = @(".env", "node_modules", "dist") | Where-Object { Test-Path (Join-Path $proj $_) }
            if ($risky) { $msg = "this project has $($risky -join ', ') readable with no permissions.deny rules. Offer token-saver recipe #1 (one settings.json block)." }
        }
    }
    "read-guard" {
        if ($sjRaw -notmatch "big_read_guard") {
            $big = Get-ChildItem $proj -File -Recurse -Depth 2 |
                Where-Object { $_.FullName -notmatch $junkPath -and $_.Length -gt 200KB } |
                Select-Object -First 1
            if ($big) { $msg = "files over 200KB here and no read-guard hook - one careless full read of $($big.Name) costs ~$([int]($big.Length/4)) tokens. Offer token-saver recipe #2." }
        }
    }
    "claudemd-bloat" {
        $cm = Join-Path $proj "CLAUDE.md"
        if (Test-Path $cm) {
            $w = ((Get-Content $cm -Raw) -split "\s+" | Where-Object { $_ }).Count
            if ($w -gt 300) { $msg = "CLAUDE.md here is $w words (~$([int]($w*1.3)) tokens riding along every turn). Offer to compress it (token-saver recipe #3)." }
        }
    }
    "claudemd-rules" {
        $cm = Join-Path $proj "CLAUDE.md"
        if (Test-Path $cm) {
            $raw = Get-Content $cm -Raw
            if (($raw -notmatch "grep|Grep") -or ($raw -notmatch "restate|preamble|bullets|minimal prose")) {
                $msg = "CLAUDE.md here lacks the frugality/output rules block. Offer the paste-in lines it is missing (token-saver recipe #4)."
            }
        }
    }
    "big-logs" {
        $log = Get-ChildItem $proj -File -Recurse -Depth 2 -Filter *.log |
            Where-Object { $_.FullName -notmatch $junkPath -and $_.Length -gt 100KB } |
            Select-Object -First 1
        if ($log) { $msg = "big log present ($($log.Name), $([int]($log.Length/1KB)) KB). If asked about it, use the logq.py pattern - never read it raw (token-saver heavy-data.md)." }
    }
    "global-claudemd" {
        $g = Join-Path $env:USERPROFILE ".claude\CLAUDE.md"
        if (Test-Path $g) {
            $w = ((Get-Content $g -Raw) -split "\s+" | Where-Object { $_ }).Count
            # 800, not 500: compressed 1 Oct 2026 to ~730 words with every rule kept; fire only on regrowth
            if ($w -gt 800) { $msg = "global ~/.claude/CLAUDE.md is $w words - it rides in EVERY session of every project. Offer to compress it (token-saver recipe #3)." }
        }
    }
}
if ($msg) { Write-Output "[token-saver lite check $($idx+1)/$($checks.Count): $name] $msg" }
