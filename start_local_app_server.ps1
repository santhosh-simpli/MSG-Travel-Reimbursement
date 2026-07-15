$ErrorActionPreference = 'Stop'

$workspace = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $workspace

$python = Join-Path $workspace '.venv\Scripts\python.exe'
$log = Join-Path $workspace 'local_http_8010.combined.log'

& $python -m http.server 8010 --bind 127.0.0.1 *>> $log
