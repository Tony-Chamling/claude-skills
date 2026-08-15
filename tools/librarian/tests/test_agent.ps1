$root = Split-Path -Parent $PSScriptRoot
. "$root\tests\assert.ps1"
. "$root\lib\Frontmatter.ps1"

$path = "C:\Users\MIS Lakshman\.claude\agents\librarian.md"
Assert-True (Test-Path $path) 'agent file exists'

$text = [System.IO.File]::ReadAllText($path)
$fm = Get-Frontmatter $text

Assert-Equal $fm['name'] 'librarian' 'name is librarian'
Assert-Equal $fm['model'] 'haiku' 'model is haiku'
Assert-Equal $fm['memory'] 'user' 'memory scope is user'
Assert-GreaterThan $fm['description'].Length 100 'description is substantive'

# --- Phase 1: no write capability, by absence rather than instruction ---
Assert-Equal $fm['tools'] 'Read, Glob, Grep' 'tools are read-only'
Assert-True ($fm['tools'] -notmatch 'Edit|Write|Bash|NotebookEdit') 'no write or exec tool present'

# --- body must actually point at the catalogue and explain the facts ---
Assert-Match $text 'library\.tsv' 'body references the catalogue'
Assert-Match $text '##COLLIDE' 'body explains the collision facts'
Assert-Match $text '##NODESC' 'body explains the auto-trigger gap'

Exit-Tests -MinAssertions 10
