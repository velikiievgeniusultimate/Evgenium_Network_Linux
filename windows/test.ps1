param([string]$Package)
$ErrorActionPreference='Stop'
foreach($file in Get-ChildItem $PSScriptRoot -Filter '*.ps1'){$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile($file.FullName,[ref]$t,[ref]$e);if($e.Count){throw ($e | Out-String)}}
if($env:OS -ne 'Windows_NT'){Write-Output 'PowerShell syntax PASS; Windows networking/DPAPI not tested on Linux.';return}
[Reflection.Assembly]::LoadFile((Join-Path $Package 'Evgenium.exe')) | Out-Null
. (Join-Path $PSScriptRoot 'Evgenium.ps1') -Command selftest -ExecutableDirectory $Package
. (Join-Path $PSScriptRoot 'Policy.ps1')
function Reject($Block){$caught=$false;try{& $Block}catch{$caught=$true};if(!$caught){throw 'Expected rejection'}}
Self-Test
$baseProfile=[pscustomobject]@{schema=1;public_key='AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE=';endpoint='195.209.211.163:51820';address='10.78.0.2/32';dns=@('1.1.1.1','1.0.0.1');mtu=1280;allowed_ips=@('0.0.0.0/0','::/0')}
foreach($addr in @('10.78.0.2/32','10.78.0.255/32','10.78.1.0/32','10.78.1.1/32','10.78.255.254/32')){$p=$baseProfile.PSObject.Copy();$p.address=$addr;Validate-Profile $p}
foreach($addr in @('10.78.0.0/32','10.78.0.1/32','10.78.255.255/32','10.78.1.2/24','10.78.01.2/32','10.79.0.2/32','10.78.1.2')){$p=$baseProfile.PSObject.Copy();$p.address=$addr;Reject{Validate-Profile $p}}
if((Compare-SemVer '0.3.0' '0.3.1-exp.1') -ne -1 -or (Compare-SemVer '0.3.1-exp.1' '0.3.1-exp.2') -ne -1 -or (Compare-SemVer '0.3.1-exp.2' '0.3.1-exp.10') -ne -1 -or (Compare-SemVer '0.3.1-exp.10' '0.3.1-rc.1') -ne -1 -or (Compare-SemVer '0.3.1-rc.1' '0.3.1') -ne -1 -or (Compare-SemVer '0.3.1' '0.3.1-rc.1') -ne 1 -or (Compare-SemVer '0.3.0' '0.3.0') -ne 0){throw 'Compare-SemVer ordering failed'}
if($script:Manifests['stable'] -notmatch '/releases/windows/stable\.json$' -or $script:Manifests['experimental'] -notmatch '/releases/windows/experimental\.json$'){throw 'Unexpected manifest channel URLs'}
$good=[pscustomobject]@{schema=2;channel='stable';prerelease=$false;version='0.3.0';installer_url='https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.0/Evgenium-Windows-0.3.0-x64-Setup.exe';installer_sha256=('a'*64);installer_size=1000000}
Validate-Manifest $good 'stable'
$expGood=[pscustomobject]@{schema=2;channel='experimental';prerelease=$true;version='0.3.1-exp.1';installer_url='https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.1-exp.1/Evgenium-Windows-0.3.1-exp.1-x64-Setup.exe';installer_sha256=('b'*64);installer_size=1000000}
Validate-Manifest $expGood 'experimental'
Reject{Validate-Manifest $expGood 'stable'}
$badPreStable=$good.PSObject.Copy();$badPreStable.prerelease=$true;Reject{Validate-Manifest $badPreStable 'stable'}
$badChStable=$good.PSObject.Copy();$badChStable.channel='experimental';Reject{Validate-Manifest $badChStable 'stable'}
$badChExp=$expGood.PSObject.Copy();$badChExp.channel='stable';Reject{Validate-Manifest $badChExp 'experimental'}
foreach($entry in @(@('version','../../evil'),@('version','0.2.0;calc'),@('installer_url','https://evil.test/update.exe'),@('installer_sha256','abc'),@('installer_size',0),@('installer_size',200000000))){$bad=$good.PSObject.Copy();$bad.($entry[0])=$entry[1];Reject{Validate-Manifest $bad}}
& { function Get-NetRoute { return $null }; $lan=@(Get-LAN); if($lan.Count -ne 0){throw 'Expected empty Get-LAN when route missing'} }
$temp=Join-Path $env:RUNNER_TEMP ('evg-unit-'+[Guid]::NewGuid().ToString('N'));$null=New-Item -ItemType Directory $temp
try{
 $path=Join-Path $temp 'setup.exe';[IO.File]::WriteAllBytes($path,(New-Object byte[] 100000));$manifest=$good.PSObject.Copy();$manifest.installer_size=100000;$manifest.installer_sha256=(Get-FileHash $path).Hash.ToLowerInvariant();Assert-Installer $path $manifest;[IO.File]::AppendAllText($path,'tampered');Reject{Assert-Installer $path $manifest}
 $private=Join-Path $temp 'private';Protect-Directory $private;$acl=Get-Acl $private;if(!$acl.AreAccessRulesProtected){throw 'ACL inherits'}
 foreach($rule in $acl.Access){$sid=$rule.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value;if($sid -notin @($script:Sid,'S-1-5-18','S-1-5-32-544')){throw 'Unexpected ACL principal'}}
 $outside=Join-Path $temp 'outside';$tree=Join-Path $temp 'tree';$null=New-Item -ItemType Directory $outside;$null=New-Item -ItemType Directory $tree;$link=Join-Path $tree 'junction';$null=New-Item -ItemType Junction -Path $link -Target $outside;Reject{Assert-SafeTree $tree};[IO.Directory]::Delete($link)
 $secret='unit-test-not-a-real-token';if((Unseal (Seal $secret)) -cne $secret){throw 'DPAPI roundtrip'}
 $savedData=$script:Data;$savedStatePath=$script:StatePath
 try{$script:Data=$private;$script:StatePath=Join-Path $private 'unicode-state.json';$state=Read-State;$state.name='Устройство — Проверка ё';Save-State $state;if((Read-State).name -cne $state.name){throw 'UTF-8 device name did not survive restart'}}finally{$script:Data=$savedData;$script:StatePath=$savedStatePath}
 $key=Invoke-Engine 'keygen' | ConvertFrom-Json;if(!(Check-Key $key.private_key) -or !(Check-Key $key.public_key)){throw 'Key generation'};if((Invoke-Engine 'pubkey' $key.private_key) -cne $key.public_key){throw 'Key pipe roundtrip'};$key=$null
 foreach($pair in @(@('applications',"bad.exe`nmalicious"),@('networks','0.0.0.0/0'),@('networks','https://example.com/x'),@('ports','udp:53:out'),@('dns','127.0.0.1'))){Reject{Normalize-Exception $pair[0] $pair[1]}}
}finally{Remove-Item -LiteralPath $temp -Recurse -Force}
$worker=[EvgeniumProcess]::Run((Join-Path $Package 'Evgenium.exe'),'--command support-check-temp','',12000)
if($worker.ExitCode -ne 0 -or !$worker.Output){throw "Packaged support worker failed (exit=$($worker.ExitCode), bytes=$($worker.Output.Length))"}
$probe=$worker.Output | ConvertFrom-Json
if($probe.status -ne 'ok' -or !$probe.cleanup_ok){throw "Packaged support file test failed: $($probe | ConvertTo-Json -Compress)"}
Write-Output 'Packaged support worker returned a successful local file probe: PASS'
Write-Output 'GUI package, strict update validation, DPAPI, ACL, private key pipes and safe uninstall traversal: PASS'

$runtime=Join-Path $Package 'port-runtime\python.exe'
& $runtime -I -B -c 'import runpy,sys; p=sys.argv[2]; sys.path.insert(0,sys.argv[1]); sys.argv=[p,sys.argv[3]]; runpy.run_path(p,run_name=__name__)' $Package (Join-Path $PSScriptRoot 'test_zapret_cleanup.py') CleanupTest.test_confirm_cleanup
if($LASTEXITCODE){throw 'Bundled ownership-aware cleanup failed'}
