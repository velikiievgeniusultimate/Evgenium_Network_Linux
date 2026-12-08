param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
$package=Join-Path $Output ('Evgenium-Windows-'+(Get-Content (Join-Path $PSScriptRoot 'VERSION') -Raw).Trim()+'-x64')
$python=Join-Path $package 'port-runtime\python.exe'
$tool=Join-Path $package 'live_support.py'
if(!(Test-Path $tool)){throw 'Missing support client'}
$testRoot=Join-Path $env:RUNNER_TEMP ('live-support-'+[Guid]::NewGuid().ToString('N'))
$original=$env:LOCALAPPDATA
try {
    $env:LOCALAPPDATA=$testRoot
    $state=New-Item -ItemType Directory -Force (Join-Path $testRoot 'EvgeniumNetwork\private')
    Add-Type -AssemblyName System.Security
    $cipher=[Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::UTF8.GetBytes('synthetic-test-token'),$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    @{token=[Convert]::ToBase64String($cipher);device='fixture-device'}|ConvertTo-Json|Set-Content (Join-Path $state.FullName 'state.json') -Encoding UTF8
    $probe=Join-Path $testRoot 'check.py'
    'import runpy,sys; m=runpy.run_path(sys.argv[1]); assert m["windows_identity"]()==("synthetic-test-token","fixture-device")'|Set-Content $probe -Encoding ASCII
    & $python -I $probe $tool
    if($LASTEXITCODE){throw 'DPAPI support identity test failed'}
    $engine=Join-Path $package 'EvgeniumEngine.exe'
    $key=(& $engine support-keygen | Out-String | ConvertFrom-Json)
    if($LASTEXITCODE -or $key.public -notmatch '^ssh-ed25519 [A-Za-z0-9+/]{68}$' -or $key.private -notmatch 'BEGIN PRIVATE KEY'){throw 'Ephemeral SSH identity unavailable'}
} finally {
    $env:LOCALAPPDATA=$original
    if(Test-Path $testRoot){Remove-Item -LiteralPath $testRoot -Recurse -Force}
}
