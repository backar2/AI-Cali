# Run the local regulation gate on one JSON draft.
param([Parameter(Mandatory=$true, Position=0)][string]$Request)
$ErrorActionPreference = 'Stop'
if ($args.Count) { throw 'Usage: .\cali.ps1 request.json' }
$entry = Join-Path $PSScriptRoot 'tools\cali.py'
$python311 = Join-Path $HOME 'AppData\Local\Programs\Python\Python311\python.exe'
if (Test-Path -LiteralPath $python311 -PathType Leaf) {
    & $python311 -I -B $entry $Request
} elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3.11 -I -B $entry $Request
} else {
    throw 'Run tools/cali.py with Python 3.11 and the -I -B flags.'
}
exit $LASTEXITCODE
