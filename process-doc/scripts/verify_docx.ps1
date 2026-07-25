# verify_docx.ps1 - print the visible text of a .docx without opening Word.
#
#   powershell -File verify_docx.ps1 "D:\Download\My-Doc.docx"
#
# Why this exists: the usual "render to PDF and look at the pages" check does not
# work on this PC. LibreOffice isn't installed, and Word IS installed but Quick
# Heal kills its PDF-export module mid-run (leaving stuck WINWORD.EXE processes).
# Reading word/document.xml straight out of the .docx zip proves the content is
# all there, which is the thing actually worth checking.
#
# NOTE: keep this file pure ASCII. Windows PowerShell 5.1 reads .ps1 as ANSI,
# so smart quotes or dashes here corrupt the script itself.
param(
  [Parameter(Mandatory = $true)][string]$Path
)

if (-not (Test-Path $Path)) { Write-Error "Not found: $Path"; exit 1 }

Add-Type -AssemblyName System.IO.Compression.FileSystem
$full = (Resolve-Path $Path).Path
$zip = [System.IO.Compression.ZipFile]::OpenRead($full)
try {
  $entry = $zip.Entries | Where-Object { $_.FullName -eq 'word/document.xml' }
  if (-not $entry) {
    Write-Error "No word/document.xml - not a valid .docx?"
    exit 1
  }
  $reader = New-Object System.IO.StreamReader($entry.Open())
  $xml = $reader.ReadToEnd()
  $reader.Close()
}
finally { $zip.Dispose() }

# Paragraph ends become newlines, then strip all remaining tags.
$t = [regex]::Replace($xml, '</w:p>', "`n")
$t = [regex]::Replace($t, '<[^>]+>', '')
$t = [System.Net.WebUtility]::HtmlDecode($t)
($t -split "`n" | Where-Object { $_.Trim() -ne '' }) -join "`n"

$name = Split-Path $full -Leaf
$size = (Get-Item $full).Length
Write-Host ""
Write-Host "--- $name ($size bytes) ---"
