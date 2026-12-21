$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $PSScriptRoot "innosetup.exe"
$dir = Join-Path $PSScriptRoot "InnoSetup"
$log = Join-Path $PSScriptRoot "inno_install.log"
$args = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER", "/NOICONS", "/DIR=$dir", "/LOG=$log")
$p = Start-Process -FilePath $exe -ArgumentList $args -Wait -PassThru
Write-Output "exit=$($p.ExitCode)"
Get-Content $log -ErrorAction SilentlyContinue | Select-Object -Last 8
Test-Path (Join-Path $dir "ISCC.exe")
