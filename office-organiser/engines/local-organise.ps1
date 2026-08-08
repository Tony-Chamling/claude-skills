<#
.SYNOPSIS
    Office Organiser - local Windows engine. Inventory, plan, apply, undo.

.DESCRIPTION
    Three modes, run in this order:

      Inventory   READ-ONLY. Scans the folder, writes inventory.csv and an
                  editable plan.csv. Touches nothing.
      Apply       Executes ONLY plan.csv rows where Approve = YES.
                  Writes undo.csv as it goes.
      Undo        Reverses undo.csv, newest action first.

    Nothing is ever deleted. The strongest action is REVIEW, which moves a
    file into a "Review" subfolder you can empty yourself after looking.

    Duplicate detection uses the fclones funnel: group by size first, and
    hash only the groups with two or more members. On a document archive
    that skips most of the collection.

.PARAMETER Path
    Folder to organise.

.PARAMETER Mode
    Inventory (default), Apply, or Undo.

.PARAMETER ReportDir
    Where the CSVs live. Defaults to a _organiser folder beside Path.

.EXAMPLE
    .\local-organise.ps1 -Path "D:\Download" -Mode Inventory
    .\local-organise.ps1 -Path "D:\Download" -Mode Apply
    .\local-organise.ps1 -Path "D:\Download" -Mode Undo
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Path,

    [ValidateSet("Inventory", "Apply", "Undo")]
    [string] $Mode = "Inventory",

    [string] $ReportDir,

    # Folders that must never be reorganised: dependency trees, version-control
    # internals, build output, and deliberate backup copies. Their contents are
    # meant to be redundant - "duplicates" inside them are correct, and moving
    # anything breaks the project that owns them. Without this, a scan of a
    # developer folder is overwhelmingly noise.
    [string[]] $ExcludeDirs = @(
        "node_modules", ".git", ".svn", "__pycache__", "venv", ".venv",
        "dist", "build", ".next", "bower_components", ".cache", "site-packages"
    ),

    # Regex matched against the relative path. Default catches dated backup
    # folders like ".backup-2026-07-18" or "apps-script.backup-2026-07-22".
    [string] $ExcludePattern = '\.backup|backup-\d{4}-\d{2}-\d{2}|\.bak\b'
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Path)) { throw "Folder not found: $Path" }

# Get-Item, not Resolve-Path. Resolve-Path preserves an 8.3 short name
# ("C:\Users\MISLAK~1\...") if that is what the caller passed, while
# Get-ChildItem always returns the long form ("C:\Users\MIS Lakshman\...").
# Mixing the two silently corrupts every relative path by the length
# difference and stops the report folder from being excluded from its own scan.
$Root = (Get-Item -LiteralPath $Path).FullName

if (-not $ReportDir) { $ReportDir = Join-Path $Root "_organiser" }
if (-not (Test-Path -LiteralPath $ReportDir)) {
    New-Item -ItemType Directory -Path $ReportDir -Force | Out-Null
}

$InventoryCsv = Join-Path $ReportDir "inventory.csv"
$PlanCsv      = Join-Path $ReportDir "plan.csv"
$UndoCsv      = Join-Path $ReportDir "undo.csv"
$ReviewDir    = Join-Path $Root "Review"

$JunkNames = @("thumbs.db", "desktop.ini", ".ds_store")


# ============================================================
#  INVENTORY  (read-only)
# ============================================================

function Invoke-Inventory {
    Write-Host "Scanning $Root ..." -ForegroundColor Cyan

    $all = Get-ChildItem -LiteralPath $Root -Recurse -File -ErrorAction SilentlyContinue |
           Where-Object { $_.FullName -notlike "$ReportDir*" -and
                          $_.FullName -notlike "$ReviewDir*" }

    $files = $all | Where-Object { -not (Test-Excluded $_.FullName) }

    if (-not $files) { Write-Host "No files found."; return }
    $hidden = @($all).Count - @($files).Count
    Write-Host "  $(@($files).Count) files"
    if ($hidden -gt 0) {
        Write-Host "  $hidden skipped (dependency, version-control or backup folders)" -ForegroundColor DarkGray
    }

    # -- the funnel: size first, hash only what could possibly collide -----
    $sizeGroups = $files | Group-Object Length | Where-Object { $_.Count -gt 1 }
    $candidates = $sizeGroups | ForEach-Object { $_.Group }
    Write-Host "  $($candidates.Count) files share a size - hashing only those"

    $hashOf = @{}
    foreach ($f in $candidates) {
        if ($f.Name -like '~$*') { continue }        # Office lock file
        try {
            $hashOf[$f.FullName] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
        } catch {
            Write-Warning "Could not hash $($f.Name): $($_.Exception.Message)"
        }
    }

    # -- inventory ---------------------------------------------------------
    $inventory = foreach ($f in $files) {
        [pscustomobject]@{
            Path     = $f.FullName.Substring($Root.Length).TrimStart('\')
            Name     = $f.Name
            Ext      = $f.Extension.TrimStart('.')
            Size     = $f.Length
            Created  = $f.CreationTime.ToString("yyyy-MM-dd HH:mm")
            Modified = $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
            Depth    = ($f.FullName.Substring($Root.Length).TrimStart('\') -split '\\').Count
            Hash     = $(if ($hashOf.ContainsKey($f.FullName)) { $hashOf[$f.FullName] } else { "" })
            FullPath = $f.FullName
        }
    }
    $inventory | Export-Csv -LiteralPath $InventoryCsv -NoTypeInformation -Encoding utf8

    # -- date sanity check -------------------------------------------------
    $byDay = $inventory | Group-Object { $_.Created.Substring(0, 10) } |
             Sort-Object Count -Descending
    $topShare = if ($inventory.Count) { $byDay[0].Count / $inventory.Count } else { 0 }
    if ($topShare -gt 0.4) {
        Write-Host ""
        Write-Host ("  WARNING: {0:P0} of files were created on {1}." -f $topShare, $byDay[0].Name) -ForegroundColor Yellow
        Write-Host "  That is a bulk copy or migration - the file dates are the date they" -ForegroundColor Yellow
        Write-Host "  landed here, not the date of the documents. Do not sort by date." -ForegroundColor Yellow
    }

    # -- build the plan ----------------------------------------------------
    $plan = New-Object System.Collections.ArrayList

    # true duplicates: identical hash. Keep the oldest.
    $inventory | Where-Object { $_.Hash } | Group-Object Hash |
        Where-Object { $_.Count -gt 1 } | ForEach-Object {
            # Oldest wins; on a tie prefer the copy nearest the root, then
            # alphabetical, so the choice is deterministic across runs rather
            # than dependent on enumeration order.
            $ordered = $_.Group | Sort-Object Created, Depth, Path
            $keeper  = $ordered[0]
            foreach ($dupe in $ordered | Select-Object -Skip 1) {
                [void]$plan.Add([pscustomobject]@{
                    Action       = "REVIEW"
                    Approve      = ""
                    Name         = $dupe.Name
                    CurrentPath  = $dupe.Path
                    ProposedPath = "Review\$($dupe.Name)"
                    Reason       = "Byte-identical to '$($keeper.Path)', which is older."
                    FullPath     = $dupe.FullPath
                })
            }
        }

    # junk
    foreach ($f in $inventory) {
        if ($JunkNames -contains $f.Name.ToLower() -or $f.Name -like '~$*') {
            [void]$plan.Add([pscustomobject]@{
                Action       = "REVIEW"
                Approve      = ""
                Name         = $f.Name
                CurrentPath  = $f.Path
                ProposedPath = "Review\$($f.Name)"
                Reason       = "Windows junk / Office lock file, carries no content."
                FullPath     = $f.FullPath
            })
        }
    }

    # archive beside its own extracted folder
    $folderNames = @{}
    Get-ChildItem -LiteralPath $Root -Recurse -Directory -ErrorAction SilentlyContinue |
        Where-Object { -not (Test-Excluded $_.FullName) } |
        ForEach-Object { $folderNames[(Get-NormalName $_.Name)] = $_.FullName }
    foreach ($f in $inventory | Where-Object { $_.Ext -eq "zip" }) {
        $key = Get-NormalName ($f.Name -replace '\.zip$', '')
        if ($folderNames.ContainsKey($key)) {
            [void]$plan.Add([pscustomobject]@{
                Action       = "REVIEW"
                Approve      = ""
                Name         = $f.Name
                CurrentPath  = $f.Path
                ProposedPath = "Review\$($f.Name)"
                Reason       = "Looks already extracted into '$($folderNames[$key])'. Verify that folder is complete first."
                FullPath     = $f.FullPath
            })
        }
    }

    $plan | Export-Csv -LiteralPath $PlanCsv -NoTypeInformation -Encoding utf8

    # -- versions: same name, different content. Reported, never planned. --
    # Size is a discriminator in its own right: two files with the same name and
    # different sizes are definitely different, and they never got hashed (the
    # funnel only hashes files that share a size). Filtering on hash alone would
    # miss exactly the case this check exists for.
    # @() matters: with a single match, $versions.Count would return that
    # group's item count instead of the number of groups.
    $versions = @($inventory | Group-Object Name | Where-Object {
        $_.Count -gt 1 -and (
            ($_.Group.Size | Select-Object -Unique).Count -gt 1 -or
            (($_.Group | Where-Object { $_.Hash }).Hash | Select-Object -Unique).Count -gt 1
        )
    })

    Write-Host ""
    Write-Host "Inventory : $InventoryCsv" -ForegroundColor Green
    Write-Host "Plan      : $PlanCsv  ($($plan.Count) proposed rows, none approved)" -ForegroundColor Green
    if ($versions) {
        Write-Host ""
        Write-Host "$($versions.Count) filename(s) exist in more than one version" -ForegroundColor Yellow
        Write-Host "(same name, different contents). Deliberately NOT planned - open and compare:" -ForegroundColor Yellow
        $versions | Select-Object -First 10 | ForEach-Object {
            Write-Host "  $($_.Name)"
            $_.Group | ForEach-Object { Write-Host "      $($_.Size) bytes  $($_.Modified)  $($_.Path)" }
        }
    }
    Write-Host ""
    Write-Host "Nothing has been changed. Open plan.csv, put YES in the Approve column" -ForegroundColor Cyan
    Write-Host "on the rows you want, save it, then run with -Mode Apply." -ForegroundColor Cyan
}


# ============================================================
#  APPLY  (only rows marked YES)
# ============================================================

function Invoke-Apply {
    if (-not (Test-Path -LiteralPath $PlanCsv)) { throw "No plan.csv. Run -Mode Inventory first." }

    $plan     = Import-Csv -LiteralPath $PlanCsv
    $approved = $plan | Where-Object { $_.Approve.Trim().ToUpper() -eq "YES" }

    if (-not $approved) {
        Write-Host "No rows marked YES in $PlanCsv - nothing to do." -ForegroundColor Yellow
        return
    }
    Write-Host "Applying $($approved.Count) approved row(s) of $($plan.Count)..." -ForegroundColor Cyan

    $undo = New-Object System.Collections.ArrayList
    $done = 0; $failed = 0; $collided = 0
    $acted = @{}       # a plan can legitimately list one file twice (e.g. it is
                       # both a duplicate and a loose file). The first approved
                       # action wins; acting twice would chase a file that has
                       # already moved and report a spurious failure.

    foreach ($row in $approved) {
        try {
            if ($acted.ContainsKey($row.FullPath)) {
                Write-Host "  already handled by an earlier row: $($row.Name)" -ForegroundColor DarkGray
                $collided++; continue
            }
            if (-not (Test-Path -LiteralPath $row.FullPath)) {
                Write-Warning "Gone already: $($row.Name)"; $failed++; continue
            }
            $acted[$row.FullPath] = $true

            switch ($row.Action.ToUpper()) {
                "REVIEW" {
                    if (-not (Test-Path -LiteralPath $ReviewDir)) {
                        New-Item -ItemType Directory -Path $ReviewDir -Force | Out-Null
                    }
                    $dest = Join-Path $ReviewDir (Get-FreeName $ReviewDir $row.Name)
                    Move-Item -LiteralPath $row.FullPath -Destination $dest
                    [void]$undo.Add([pscustomobject]@{
                        Timestamp = (Get-Date).ToString("s"); Action = "MOVE"
                        From = $row.FullPath; To = $dest
                    })
                    $done++
                }
                "MOVE" {
                    $destDir = Join-Path $Root (Split-Path $row.ProposedPath -Parent)
                    if (-not (Test-Path -LiteralPath $destDir)) {
                        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
                    }
                    $dest = Join-Path $destDir (Get-FreeName $destDir $row.Name)
                    Move-Item -LiteralPath $row.FullPath -Destination $dest
                    [void]$undo.Add([pscustomobject]@{
                        Timestamp = (Get-Date).ToString("s"); Action = "MOVE"
                        From = $row.FullPath; To = $dest
                    })
                    $done++
                }
                "RENAME" {
                    $newName = Split-Path $row.ProposedPath -Leaf
                    $dest    = Join-Path (Split-Path $row.FullPath -Parent) $newName
                    Rename-Item -LiteralPath $row.FullPath -NewName $newName
                    [void]$undo.Add([pscustomobject]@{
                        Timestamp = (Get-Date).ToString("s"); Action = "RENAME"
                        From = $row.FullPath; To = $dest
                    })
                    $done++
                }
                default { }   # LEAVE
            }
        } catch {
            Write-Warning "$($row.Name): $($_.Exception.Message)"
            $failed++
        }
    }

    if ($undo.Count) {
        $existing = if (Test-Path -LiteralPath $UndoCsv) { Import-Csv -LiteralPath $UndoCsv } else { @() }
        @($existing) + @($undo) | Export-Csv -LiteralPath $UndoCsv -NoTypeInformation -Encoding utf8
    }

    Write-Host ""
    Write-Host "Applied: $done   Failed: $failed$(if ($collided) { "   Superseded: $collided" })" -ForegroundColor Green
    Write-Host "Undo log: $UndoCsv  - run with -Mode Undo to reverse all of it." -ForegroundColor Cyan
}


# ============================================================
#  UNDO
# ============================================================

function Invoke-Undo {
    if (-not (Test-Path -LiteralPath $UndoCsv)) { Write-Host "Nothing to undo."; return }

    $log  = @(Import-Csv -LiteralPath $UndoCsv)
    $back = 0; $failed = 0

    [array]::Reverse($log)                      # newest first
    foreach ($entry in $log) {
        try {
            if (-not (Test-Path -LiteralPath $entry.To)) {
                Write-Warning "Not where we left it: $($entry.To)"; $failed++; continue
            }
            $parent = Split-Path $entry.From -Parent
            if (-not (Test-Path -LiteralPath $parent)) {
                New-Item -ItemType Directory -Path $parent -Force | Out-Null
            }
            Move-Item -LiteralPath $entry.To -Destination $entry.From
            $back++
        } catch {
            Write-Warning "$($entry.To): $($_.Exception.Message)"
            $failed++
        }
    }

    Remove-Item -LiteralPath $UndoCsv -Force
    Write-Host "Reversed $back action(s). Failed: $failed" -ForegroundColor Green
}


# ============================================================
#  HELPERS
# ============================================================

<#
  Strips case, punctuation and corporate suffixes so
  "Cocetra Tradelink Pvt. Ltd" and "cocetra tradelink" collapse together.
  Conservative on purpose - it will not match abbreviations like CTPL,
  because guessing those produces false pairs.
#>
# True if the path sits inside an excluded folder. Matched on whole path
# segments so a file merely named "build-notes.txt" is not caught.
function Test-Excluded {
    param([string] $FullPath)
    $rel = $FullPath.Substring($Root.Length).TrimStart('\')
    foreach ($seg in ($rel -split '\\')) {
        if ($ExcludeDirs -contains $seg) { return $true }
    }
    if ($ExcludePattern -and $rel -match $ExcludePattern) { return $true }
    return $false
}

function Get-NormalName {
    param([string] $Name)
    $n = $Name.ToLower()
    $n = $n -replace '[._\-\(\)\[\],''"]', ' '
    $n = $n -replace '\b(pvt|private|ltd|limited|llp|co|company|the)\b', ' '
    $n = $n -replace '\b(19|20)\d{2}\s*[-/]?\s*\d{2,4}\b', ' '
    ($n -replace '\s+', ' ').Trim()
}

# Never silently overwrite. If the name is taken, suffix it.
function Get-FreeName {
    param([string] $Dir, [string] $Name)
    if (-not (Test-Path -LiteralPath (Join-Path $Dir $Name))) { return $Name }
    $base = [IO.Path]::GetFileNameWithoutExtension($Name)
    $ext  = [IO.Path]::GetExtension($Name)
    $i = 2
    while (Test-Path -LiteralPath (Join-Path $Dir "$base ($i)$ext")) { $i++ }
    "$base ($i)$ext"
}


switch ($Mode) {
    "Inventory" { Invoke-Inventory }
    "Apply"     { Invoke-Apply }
    "Undo"      { Invoke-Undo }
}
