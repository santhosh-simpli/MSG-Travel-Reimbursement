$ErrorActionPreference = 'Stop'


$workspace = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $workspace

$python = Join-Path $workspace '.venv\Scripts\python.exe'
$logOut = Join-Path $workspace 'local_http_8010.stdout.log'
$logErr = Join-Path $workspace 'local_http_8010.stderr.log'

$proc = Start-Process -FilePath $python `
	-ArgumentList '-m', 'http.server', '8010', '--bind', '127.0.0.1' `
	-RedirectStandardOutput $logOut `
	-RedirectStandardError $logErr `
	-NoNewWindow `
	-PassThru

$proc.WaitForExit()
