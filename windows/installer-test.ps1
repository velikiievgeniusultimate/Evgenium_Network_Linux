param([string]$Output)
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted'){throw 'Disposable hosted runner only'}
$version=(Get-Content (Join-Path $PSScriptRoot 'VERSION') -Raw -Encoding UTF8).Trim();$package=Join-Path $Output ('Evgenium-Windows-'+$version+'-x64')
[Reflection.Assembly]::LoadFile((Join-Path $package 'Evgenium.exe')) | Out-Null
. (Join-Path $PSScriptRoot 'Evgenium.ps1') -Command selftest -ExecutableDirectory $package
. (Join-Path $PSScriptRoot 'Policy.ps1')
$app=Join-Path $env:ProgramFiles 'EvgeniumNetwork';$key='HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{53E2495A-A134-40DC-BA91-D2FD582DE3AD}_is1'
if((Test-Path $app) -or (Test-Path $script:AppRoot)){throw 'Previous installation; refuse destructive test'}
$state=Read-State;$state.token=Seal ('EVN1-'+('a'*43));Save-State $state;$before=(Get-FileHash $script:StatePath).Hash
function Install-Version([string]$Path,[string]$Version,[switch]$Launch){
 $flags=@('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/LOG="'+(Join-Path $Output ('install-'+$Version+'.log'))+'"'))
 if(!$Launch){$flags+='/NOLAUNCH'}
 $p=Start-Process $Path -ArgumentList $flags -PassThru
 if(!$p.WaitForExit(120000)){throw "Setup did not exit"}
 if($p.ExitCode -ne 0){throw ('Setup failed '+$p.ExitCode)}
 if((Get-ItemProperty $key).DisplayVersion -ne $Version){throw 'Windows Apps registration'}
 if((Get-FileHash $script:StatePath).Hash -cne $before){throw 'Update lost token/device identity'}
 $shortcut=Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) 'EvgeniumVPN.lnk'
 if(!(Test-Path $shortcut)){throw 'Desktop shortcut missing'}
 if(Test-Path (Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) 'Evgenium Network.lnk')){throw 'Legacy desktop shortcut remains'}
 $link=(New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
 if($link.TargetPath -ne (Join-Path $app 'Evgenium.exe') -or $link.IconLocation -notmatch 'Evgenium.exe,0$'){throw 'Desktop shortcut lacks application icon'}
 if(Test-Path (Join-Path $app 'EvgeniumCLI.exe')){throw 'Public CLI installed'}
 foreach($file in @('live_support.py','Evgenium.exe','Evgenium.exe.config','EvgeniumEngine.exe','xray.exe','wintun.dll','unins000.exe')){if(!(Test-Path (Join-Path $app $file))){throw ('Missing '+$file)}}
}
$setup=Join-Path $Output ('Evgenium-Windows-'+$version+'-x64-Setup.exe');Install-Version $setup $version;Install-Version $setup $version
$v=[version](($version -split '-')[0]);$newer=('{0}.{1}.{2}' -f $v.Major,$v.Minor,($v.Build+1))
$fixture=Join-Path $Output 'upgrade-fixture';& (Join-Path $PSScriptRoot 'build.ps1') -Output $fixture -TestVersion $newer
$oldGui=Start-Process (Join-Path $app 'Evgenium.exe') -PassThru
for($i=0;$i -lt 40;$i++){ $oldGui.Refresh();if($oldGui.MainWindowHandle -ne 0){break};Start-Sleep -Milliseconds 250 }
if($oldGui.HasExited -or $oldGui.MainWindowHandle -eq 0){throw 'Old desktop did not open'}
Install-Version (Join-Path $fixture ('Evgenium-Windows-'+$newer+'-x64-Setup.exe')) $newer -Launch
if(!$oldGui.WaitForExit(5000)){throw 'Installer left old desktop running'}
$newGui=$null
for($i=0;$i -lt 40;$i++){
  $newGui=Get-Process -Name Evgenium -ErrorAction SilentlyContinue | Where-Object {$_.Id -ne $oldGui.Id -and $_.MainWindowHandle -ne 0 -and $_.Path -eq (Join-Path $app 'Evgenium.exe')} | Select-Object -First 1
  if($newGui){break}
  Start-Sleep -Milliseconds 250
}
if(!$newGui){throw 'Installer did not reopen new desktop automatically'}
Write-Output 'Running old desktop replaced and new desktop reopened automatically: PASS'
$p=Start-Process $setup -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOLAUNCH' -Wait -PassThru
if($p.ExitCode -eq 0 -or (Get-ItemProperty $key).DisplayVersion -ne $newer){throw 'Downgrade not rejected'}
Write-Output 'Fresh setup, repair, real newer EXE upgrade, token preservation and downgrade rejection: PASS'
$p=Start-Process (Join-Path $app 'unins000.exe') -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/LOG="'+(Join-Path $Output 'uninstall.log')+'"') -Wait -PassThru
if($p.ExitCode -ne 0){throw ('Uninstall failed '+$p.ExitCode)};Start-Sleep -Seconds 2
if((Test-Path $script:AppRoot) -or (Test-Path $key) -or (Test-Path (Join-Path $app 'Evgenium.exe')) -or (Get-Service $script:EngineService -ErrorAction SilentlyContinue)){throw 'Uninstall remnants'}
foreach($folder in @('CommonPrograms','CommonDesktopDirectory')){
    if(Test-Path (Join-Path ([Environment]::GetFolderPath($folder)) 'EvgeniumVPN.lnk')){throw 'Shortcut remains'}
    if(Test-Path (Join-Path ([Environment]::GetFolderPath($folder)) 'Evgenium Network.lnk')){throw 'Legacy shortcut remains'}
}
Write-Output 'Windows Apps complete removal: no token, keys, service, application or shortcuts: PASS'
