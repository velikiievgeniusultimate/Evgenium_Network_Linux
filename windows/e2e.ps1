# Dedicated disposable Windows runner. No developer workstations.
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted'){throw 'Disposable GitHub-hosted runner only'}
if(!$env:EVG_WINDOWS_E2E_TOKEN){throw 'Temporary test token missing'}
$version=(Get-Content (Join-Path $PSScriptRoot 'VERSION') -Raw -Encoding UTF8).Trim()
$output=Join-Path $env:RUNNER_TEMP 'evgenium-windows'
$setup=Join-Path $output ('Evgenium-Windows-'+$version+'-x64-Setup.exe')
$app=Join-Path $env:ProgramFiles 'EvgeniumNetwork';$exe=Join-Path $app 'Evgenium.exe';$engine=Join-Path $app 'EvgeniumEngine.exe'
if(Test-Path $app){throw 'Existing installation; refuse test'}
$p=Start-Process $setup -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOLAUNCH' -Wait -PassThru;if($p.ExitCode){throw 'E2E setup failed'}
# Keep the test harness assembly separate: loading the installed EXE would
# lock it in powershell.exe and create an artificial installer failure.
[Reflection.Assembly]::LoadFile((Join-Path $output ('Evgenium-Windows-'+$version+'-x64/Evgenium.exe'))) | Out-Null
. (Join-Path $PSScriptRoot 'Evgenium.ps1') -Command selftest -ExecutableDirectory $app
. (Join-Path $PSScriptRoot 'Policy.ps1')
. (Join-Path $PSScriptRoot 'NetworkRecovery.ps1')
. (Join-Path $PSScriptRoot 'SupportChecks.ps1')
. (Join-Path $PSScriptRoot 'Reports.ps1')
if(!(Is-Admin)){throw 'Administrator required for disposable E2E'}
$task='Evgenium-CI-Emergency-Disconnect';$armed=$false;$off=$false
$log=Join-Path $output 'network-e2e.log'
function Note([string]$Text){[IO.File]::AppendAllText($log,$Text+"`n",(New-Object Text.UTF8Encoding($false)));Write-Output $Text}
function Probe-Http([string[]]$More=@()){
 $old=$ErrorActionPreference;$ErrorActionPreference='Continue'
 try{$text=(& curl.exe -4 --noproxy '*' --silent --show-error --max-time 12 @More 2>$null | Out-String).Trim();return @{code=$LASTEXITCODE;text=$text}}finally{$ErrorActionPreference=$old}
}
function Exit-IP([switch]$PrimaryOnly) {
 # A single external IP service can stall while the VPN and other services work.
 # Never ignore a valid but wrong IP: callers must still fail on any real leak.
 $addresses=@('https://api.ipify.org')
 if(!$PrimaryOnly){$addresses+= 'https://www.cloudflare.com/cdn-cgi/trace'}
 for($attempt=0;$attempt -lt 2;$attempt++){
  foreach($address in $addresses){
   $r=Probe-Http -More @($address)
   if($r.code -eq 0){
    if($r.text -match '^\d+\.\d+\.\d+\.\d+$'){return $r.text}
    if($r.text -match '(?m)^ip=(\d+\.\d+\.\d+\.\d+)\r?$'){return $Matches[1]}
   }
   Note ('Public IP endpoint unavailable: '+$address+' curl='+$r.code)
  }
  Start-Sleep -Seconds 1
 }
 throw 'No independent public IP endpoint replied'
}
function Wait-Connected {
 $expected=(Get-Content -LiteralPath (Join-Path $script:EngineData 'engine.json') -Raw | ConvertFrom-Json).revision
 for($i=0;$i -lt 24;$i++){$s=Read-EngineStatus;if($s.state -eq 'connected' -and $s.config_revision -eq $expected -and $s.updated -ge [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()-20){return};Start-Sleep -Seconds 2}
 $s=Read-EngineStatus;throw ('VPN never connected: '+$s.message)
}
function Assert-Estonia {if((Exit-IP) -ne '38.180.164.67'){throw 'Wrong full-device egress'} }
function Change-And-Wait([string]$Action,$Request){Change-Policy $Action $Request;Start-Sleep -Seconds 2;Wait-Connected}
$baseline=Exit-IP
$physical=Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | Select-Object -First 1
$physicalIP=(Get-NetIPAddress -InterfaceIndex $physical.InterfaceIndex -AddressFamily IPv4 | Select-Object -First 1).IPAddress
$beforeDns=@(Get-DnsClientServerAddress | Where-Object {$_.ServerAddresses.Count} | ForEach-Object {"$($_.InterfaceIndex):$($_.AddressFamily):$($_.ServerAddresses -join ',')"} | Sort-Object)
$beforeRoutes=@(Get-NetRoute -DestinationPrefix '0.0.0.0/0' | ForEach-Object {"$($_.InterfaceIndex):$($_.NextHop):$($_.RouteMetric)"} | Sort-Object)
try{
 $null=Set-Token $env:EVG_WINDOWS_E2E_TOKEN ('Windows CI '+$env:GITHUB_RUN_ID)
 # Exercise the actual packaged port client against HSVDS before changing routes.
 # A port assigned for TCP can be reserved by Hyper-V for UDP. Reserve
 # both loopback endpoints before asking the relay to publish either one.
 for($attempt=0;$attempt -lt 12;$attempt++){
  $localUdp=[Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
  $localPort=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$localUdp.Client.LocalEndPoint.Port)
  try{$localPort.Start();break}catch{
   $localUdp.Dispose();$localPort.Stop()
   if($attempt -eq 11){throw}
  }
 }
 $share=[EvgeniumPort]::new()
 $external=[Net.Sockets.TcpClient]::new()
 try {
  $identity=Read-State
  $share.Open($env:EVG_WINDOWS_E2E_TOKEN,$identity.device,$localPort.LocalEndpoint.Port,'both')
  $public=$share.Address.Split(':')
  if(!$external.ConnectAsync($public[0],[int]$public[1]).Wait(8000)){throw 'Public port unreachable'}
  $probe=[Guid]::NewGuid().ToByteArray()
  $external.GetStream().Write($probe,0,$probe.Length)
  $accept=$localPort.AcceptTcpClientAsync()
  if(!$accept.Wait(12000)){throw 'Public connection failed to reach local Windows listener'}
  $peer=$accept.Result
  try {
   $stream=$peer.GetStream();$stream.ReadTimeout=5000
   foreach($byte in $probe){if($stream.ReadByte() -ne $byte){throw 'Public port data mismatch'}}
  }finally{$peer.Dispose()}
  $guestUdp=[Net.Sockets.UdpClient]::new()
  try {
   $guestUdp.Connect($public[0],[int]$public[1])
   $null=$guestUdp.Send($probe,$probe.Length)
   $delivery=$localUdp.ReceiveAsync()
   if(!$delivery.Wait(12000)){throw 'Public UDP packet failed to reach Windows listener'}
   $packet=$delivery.Result
   if([Convert]::ToBase64String($packet.Buffer) -ne [Convert]::ToBase64String($probe)){throw 'Public UDP data mismatch'}
   $null=$localUdp.Send($packet.Buffer,$packet.Buffer.Length,$packet.RemoteEndPoint)
   $reply=$guestUdp.ReceiveAsync()
   if(!$reply.Wait(8000) -or [Convert]::ToBase64String($reply.Result.Buffer) -ne [Convert]::ToBase64String($probe)){throw 'Public UDP reply mismatch'}
  }finally{$guestUdp.Dispose()}
  Note 'Public HSVDS port: external TCP and bidirectional UDP payloads reached Windows loopback PASS.'
 }finally{$localUdp.Dispose();$external.Dispose();$share.Dispose();$localPort.Stop()}
 Remove-Item Env:EVG_WINDOWS_E2E_TOKEN
 # This SYSTEM task survives the runner losing its control channel.
 $action=New-ScheduledTaskAction -Execute $engine -Argument 'uninstall-all'
 $trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(10)
 $settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 1)
 $null=Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Settings $settings -User 'SYSTEM' -RunLevel Highest -Force;$armed=$true
 Note 'Independent SYSTEM rollback armed (10 minutes).'
 $p=Start-Process $exe -ArgumentList '--command','on' -PassThru
 if(!$p.WaitForExit(35000)){$p.Kill();throw 'Packaged connect timed out'}
 if($p.ExitCode){throw ('Packaged connect failed: '+(Read-EngineStatus).message)}
 Wait-Connected;Assert-Estonia
 $discordOk=$false
 for($i=0;$i -lt 3;$i++){$discord=Probe-Http -More @('https://discord.com/api/v10/gateway');if($discord.code -eq 0 -and $discord.text -match 'gateway.discord.gg'){$discordOk=$true;break};Start-Sleep -Seconds 2}
 if(!$discordOk){throw 'Discord API/DNS failed after bounded retries'}
 $null=Resolve-DnsName github.com -ErrorAction Stop
 Note 'Packaged EXE: full-device Estonia exit, DNS, HTTPS and Discord API PASS.'
 # Reproduce an abandoned loopback proxy on the disposable user's real WinINet.
 $savedFlags=[EvgeniumWindowsNetwork]::ProxyFlags()
 $savedServer=[EvgeniumWindowsNetwork]::ProxyServer()
 $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
 $listener.Start();$deadProxy='127.0.0.1:'+$listener.LocalEndpoint.Port
 try{
  if([EvgeniumWindowsNetwork]::RefusedLocalProxy($deadProxy)){throw 'Live proxy classified as abandoned'}
  $listener.Stop()
  [EvgeniumWindowsNetwork]::SetManualProxy(3,$deadProxy)
  if(![EvgeniumWindowsNetwork]::UsesManualProxy($deadProxy)){throw 'WinINet did not apply fixture'}
  $proxyFlags=[EvgeniumWindowsNetwork]::ProxyFlags()
  $managed=[EvgeniumWindowsNetwork]::ProxyIsManaged()
  $refused=[EvgeniumWindowsNetwork]::RefusedLocalProxy($deadProxy)
  Note ("Disposable proxy fixture: flags=$proxyFlags managed=$managed refused=$refused")
  if($managed -or !$refused -or !$((Get-EvgRefusedProxy))){throw 'Disposable Windows proxy fixture does not match an abandoned manual endpoint'}
  $broken=Test-EvgWindowsPath $false
  if($broken.estonia -or $broken.discord){throw 'Expected proxied Windows requests to fail'}
  $session=[Microsoft.PowerShell.Commands.WebRequestSession]::new()
  $null=Get-EvgSessionCsrf $session
  if(!$session.Proxy){throw 'Expected registration/report handshake to recover from failed proxy'}
  $replyId=[guid]::NewGuid().ToString('N')
  $p=Start-Process $exe -ArgumentList '--command','repair','--expected-sid',$script:Sid,'--result-id',$replyId -PassThru
  if(!$p.WaitForExit(115000)){$p.Kill();throw 'Packaged repair timed out'}
  $reply=Get-Content -LiteralPath (Join-Path $script:Data ('operation-'+$replyId+'.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
  if($p.ExitCode -or !$reply.ok -or $reply.message -notlike 'Недоступный локальный прокси выключен*'){throw ('Packaged repair failed: '+$reply.message)}
  if(([EvgeniumWindowsNetwork]::ProxyFlags() -band 2) -or [EvgeniumWindowsNetwork]::ProxyServer() -cne $deadProxy){throw 'Manual proxy state or saved address incorrect'}
  $afterRepair=Test-EvgWindowsPath $false
  if(!$afterRepair.estonia -or !$afterRepair.discord){throw 'Ordinary Windows traffic failed after recovery'}
  $restorePath=Join-Path $script:Data 'proxy-restore.json'
  if(!(Test-Path -LiteralPath $restorePath)){throw 'Missing reversible proxy state'}
  $null=Disconnect-Vpn
  if(!([EvgeniumWindowsNetwork]::ProxyFlags() -band 2) -or [EvgeniumWindowsNetwork]::ProxyServer() -cne $deadProxy -or (Test-Path -LiteralPath $restorePath)){throw 'Disconnect failed to restore original proxy'}
  $null=Connect-Vpn
  Wait-Connected
  if(([EvgeniumWindowsNetwork]::ProxyFlags() -band 2) -or !(Test-Path -LiteralPath $restorePath)){throw 'Reconnect did not automatically recover orphaned proxy'}
  $null=Disconnect-Vpn
  Note 'Dead Windows proxy reproduced; registration handshake, packaged Repair, ordinary Estonia exit and Discord API PASS.'
 }finally{$listener.Stop();[EvgeniumWindowsNetwork]::SetManualProxy($savedFlags,$savedServer)}
 $null=Connect-Vpn;Wait-Connected;Assert-Estonia

 # Loopback must work for browsers, launchers and Codex without a public bypass.
 $listener=New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback,0);$listener.Start();$local=New-Object Net.Sockets.TcpClient
 try{$local.Connect('127.0.0.1',$listener.LocalEndpoint.Port);$accepted=$listener.AcceptTcpClient();$accepted.Close()}finally{$local.Close();$listener.Stop()}
 $bound=Probe-Http -More @('--interface',$physicalIP,'https://api.ipify.org');if($bound.code -eq 0){throw 'Physical bind bypassed protection'}
 Note 'Loopback works; explicit physical-interface egress blocked.'
 # Drop only our own transport child; persistent protection must survive.
 $ours=Get-CimInstance Win32_Process | Where-Object {$_.ExecutablePath -eq (Join-Path $app 'xray.exe')}
 if(!$ours){throw 'No owned transport child'}
 $ours | ForEach-Object {Stop-Process -Id $_.ProcessId -Force}
 $bound=Probe-Http -More @('--interface',$physicalIP,'https://api.ipify.org');if($bound.code -eq 0){throw 'Traffic escaped during core failure'}
 Start-Sleep -Seconds 4;Wait-Connected;Assert-Estonia
 Note 'Owned core crash: fail-closed and automatic recovery PASS.'
 $curl=(Get-Command curl.exe).Source
 Change-And-Wait 'add' ([pscustomobject]@{category='applications';value=$curl})
 if((Exit-IP) -ne $baseline){throw 'Application exception failed'}
 Change-And-Wait 'remove' ([pscustomobject]@{category='applications';value=$curl});Assert-Estonia
 Note 'Application direct exception + removal PASS.'
 $directFolder=Join-Path $output 'direct-folder'
 $nested=Join-Path $directFolder 'helpers'
 $null=New-Item -ItemType Directory -Force $nested
 $folderCurl=Join-Path $nested 'curl.exe';Copy-Item $curl $folderCurl
 $folderRule=[pscustomobject]@{category='applications';value=($directFolder+'\')}
 Change-And-Wait 'add' $folderRule
 $directIP=(& $folderCurl -4 --noproxy '*' --silent --show-error --max-time 12 'https://api.ipify.org' | Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $directIP -ne $baseline){throw 'Direct folder did not cover a nested application'}
 Assert-Estonia
 Change-And-Wait 'remove' $folderRule
 Note 'Direct folder covers nested executable while same basename outside the folder uses VPN PASS.'
 # A process-name fixture exercises the same Windows TUN lookup used for the
 # emulator, without pretending this runner has BlueStacks or Mobile Legends.
 $split=Join-Path $output 'split-egress';$null=New-Item -ItemType Directory -Force $split
 $bluePlayer=Join-Path $split 'HD-Player.exe';Copy-Item $curl $bluePlayer
 $blueAgent=Join-Path $split 'HD-Agent.exe';$ordinaryUdp=Join-Path $split 'ordinary-udp.exe'
 $compiler=Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
 & $compiler /nologo /optimize+ /platform:x64 ('/out:'+$blueAgent) (Join-Path $PSScriptRoot 'russia-udp-test.cs')
 if($LASTEXITCODE){throw 'UDP process fixture compilation failed'};Copy-Item $blueAgent $ordinaryUdp
 Change-And-Wait 'bluestacks-russia' ([pscustomobject]@{enabled=$true})
 $r=(& $bluePlayer --noproxy '*' --silent --show-error --max-time 12 'https://api.ipify.org' | Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $r -ne '195.209.211.163'){throw 'BlueStacks-named process did not use Russian TCP exit'}
 $r=(& $blueAgent | Out-String).Trim();if($LASTEXITCODE -ne 0 -or $r -ne '195.209.211.163'){throw 'BlueStacks-named process did not use Russian UDP exit'}
 Assert-Estonia
 $r=(& $ordinaryUdp | Out-String).Trim();if($LASTEXITCODE -ne 0 -or $r -ne '38.180.164.67'){throw 'Unrelated UDP process left Estonia'}
 $discord=Probe-Http -More @('https://discord.com/api/v10/gateway');if($discord.code -ne 0 -or $discord.text -notmatch 'gateway.discord.gg'){throw 'Discord failed during split egress'}
 Note 'BlueStacks-named fixtures: TCP/UDP Russia; unrelated TCP/UDP and Discord Estonia PASS. Real emulator/game not tested.'
 $coreBefore=(Get-Process xray | Select-Object -First 1).Id
 $holdListener=New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback,0);$holdListener.Start();$holdProcess=$null
 try{
  $holdPort=$holdListener.LocalEndpoint.Port
  $holdProcess=Start-Process $bluePlayer -ArgumentList '--noproxy','*','--silent','--max-time','50',('http://127.0.0.1:'+$holdPort+'/') -PassThru
  Start-Sleep -Seconds 34
  if($holdProcess.HasExited){throw 'Named fixture did not remain alive for process discovery'}
  if((Get-Process xray | Select-Object -First 1).Id -ne $coreBefore){throw 'Application discovery restarted the VPN core'}
  Assert-Estonia
  Note 'New named process discovered without restarting TUN/core PASS.'
 }finally{
  if($holdProcess -and !$holdProcess.HasExited){$holdProcess.Kill()}
  $holdListener.Stop()
 }

 # Conflict rules must not permit physical egress or override the Russia rule.
 Change-And-Wait 'add' ([pscustomobject]@{category='applications';value=$bluePlayer})
 Change-And-Wait 'add' ([pscustomobject]@{category='ports';value='tcp:443:out'})
 $r=(& $bluePlayer --noproxy '*' --silent --show-error --max-time 12 'https://api.ipify.org' | Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $r -ne '195.209.211.163'){throw 'Direct exception overrode Russia policy'}
 $oldPreference=$ErrorActionPreference;$ErrorActionPreference='Continue'
 try{& $bluePlayer --noproxy '*' --interface $physicalIP --silent --max-time 5 'https://api.ipify.org' 2>$null | Out-Null;$escaped=$LASTEXITCODE -eq 0}finally{$ErrorActionPreference=$oldPreference}
 if($escaped){throw 'Russia-selected process escaped via physical bind'}
 Change-And-Wait 'remove' ([pscustomobject]@{category='ports';value='tcp:443:out'})
 Change-And-Wait 'remove' ([pscustomobject]@{category='applications';value=$bluePlayer})
 Change-And-Wait 'bluestacks-russia' ([pscustomobject]@{enabled=$false});Assert-Estonia
 $r=(& $bluePlayer --noproxy '*' --silent --show-error --max-time 12 'https://api.ipify.org' | Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $r -ne '38.180.164.67'){throw 'Disabling split egress did not restore Estonia'}
 Note 'Russia priority, physical-bind protection and disabling restores Estonia PASS.'
 Change-And-Wait 'add' ([pscustomobject]@{category='networks';value='=api.ipify.org'})
 if((Exit-IP -PrimaryOnly) -ne $baseline){throw 'Domain exception failed'}
 Change-And-Wait 'remove' ([pscustomobject]@{category='networks';value='=api.ipify.org'});Assert-Estonia
 Note 'Domain direct exception + removal PASS.'
 $target=(Resolve-DnsName api.ipify.org -Type A | Where-Object IPAddress | Select-Object -First 1).IPAddress
 Change-And-Wait 'add' ([pscustomobject]@{category='networks';value=($target+'/32')})
 $r=Probe-Http -More @('--resolve',('api.ipify.org:443:'+$target),'https://api.ipify.org');if($r.code -ne 0 -or $r.text -ne $baseline){throw 'IP exception failed'}
 Change-And-Wait 'remove' ([pscustomobject]@{category='networks';value=($target+'/32')});Assert-Estonia
 Note 'IP direct exception + removal PASS.'
 Change-And-Wait 'add' ([pscustomobject]@{category='ports';value='tcp:443:out'})
 if((Exit-IP) -ne $baseline){throw 'Outbound port exception failed'}
 $r=Probe-Http -More @('--interface',$physicalIP,'https://api.ipify.org');if($r.code -ne 0 -or $r.text -ne $baseline){throw 'Bound outbound port exception failed'}
 Change-And-Wait 'remove' ([pscustomobject]@{category='ports';value='tcp:443:out'});Assert-Estonia
 Note 'Port direct exception (including physical bind) + removal PASS.'
 Change-And-Wait 'add' ([pscustomobject]@{category='dns';value='1.1.1.1'})
 $null=Resolve-DnsName github.com -Server 1.1.1.1 -DnsOnly -ErrorAction Stop
 Change-And-Wait 'remove' ([pscustomobject]@{category='dns';value='1.1.1.1'});Assert-Estonia
 Note 'Explicit direct DNS exception + protected resolver restore PASS.'
 # Local DNS toggle must change its actual WFP behavior, without blocking
 # unrelated loopback IPC or sending local queries to a public resolver.
 $dnsSocket=New-Object Net.Sockets.UdpClient((New-Object Net.IPEndPoint([Net.IPAddress]::Loopback,53)))
 $dnsSocket.Client.ReceiveTimeout=700
 function Local-DNS-Probe {
  $sender=New-Object Net.Sockets.UdpClient
  try{try{$null=$sender.Send([byte[]](1,2,3,4),4,'127.0.0.1',53)}catch{}
   $peer=New-Object Net.IPEndPoint([Net.IPAddress]::Any,0)
   try{$packet=$dnsSocket.Receive([ref]$peer);return $packet.Length -eq 4}catch{return $false}
  }finally{$sender.Close()}
 }
 try{
  if(!(Local-DNS-Probe)){throw 'Default local DNS exception unavailable'}
  Change-And-Wait 'base' ([pscustomobject]@{value='dns:stub';enabled=$false})
  if(Local-DNS-Probe){throw 'Disabled local DNS base rule still bypassed VPN'}
  Change-And-Wait 'base' ([pscustomobject]@{value='dns:stub';enabled=$true})
  if(!(Local-DNS-Probe)){throw 'Re-enabled local DNS base rule unavailable'}
  Assert-Estonia;Note 'Local DNS base toggle + restore PASS.'
 }finally{$dnsSocket.Close()}
 # Test real alternate carriers and health-triggered fallback, not just scores.
 foreach($id in @('ru-tcp','ru-xhttp')){Change-And-Wait 'route' ([pscustomobject]@{value=$id});Assert-Estonia;Note ('Fixed route '+$id+' PASS.')}
 Change-And-Wait 'route' ([pscustomobject]@{value='auto'});Assert-Estonia
 $initialStatus=Read-EngineStatus
 $savedOrder=@($initialStatus.ranking | ForEach-Object {$_.id}) -join ','
 $oldRoute=$initialStatus.route
 $beforeFailover=(Get-Process xray | Select-Object -First 1).Id
 if($oldRoute -ne $initialStatus.ranking[0].id){throw 'Automatic start did not use saved leader'}
 $rule='Evgenium-CI-Drop-Selected-Carrier'
 try{
  if($oldRoute -eq 'ru-wg'){$program=$engine;$protocol='UDP';$port=51820}else{$program=Join-Path $app 'xray.exe';$protocol='TCP';$port=if($oldRoute -eq 'ru-tcp'){24580}else{24581}}
  $null=New-NetFirewallRule -Name $rule -DisplayName $rule -Direction Outbound -Action Block -Program $program -Protocol $protocol -RemoteAddress 195.209.211.163 -RemotePort $port
  $timer=[Diagnostics.Stopwatch]::StartNew()
  $switched=$false
  for($i=0;$i -lt 256;$i++){Start-Sleep -Milliseconds 250;$s=Read-EngineStatus;if($s.state -eq 'connected' -and $s.route -ne $oldRoute){$switched=$true;break}}
  if(!$switched){throw 'Automatic carrier fallback failed'}; $timer.Stop(); Note ('Carrier recovery took '+$timer.ElapsedMilliseconds+' ms');Assert-Estonia
  if((Get-Process xray | Select-Object -First 1).Id -ne $beforeFailover){throw 'Carrier failover restarted working TUN/core'}
  Note 'Carrier failover preserved the Xray process and TUN session PASS.'
  Note ('Blocked '+$oldRoute+' -> automatic '+$s.route+' fallback PASS.')
 }finally{Remove-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue}
 if((@((Read-EngineStatus).ranking | ForEach-Object {$_.id}) -join ',') -ne $savedOrder){throw 'Failover changed saved route order'}
 Change-And-Wait 'route' ([pscustomobject]@{value='auto'});Assert-Estonia
 if((Read-EngineStatus).route -ne $oldRoute){throw 'New automatic connection did not return to leader'}
 if((@((Read-EngineStatus).ranking | ForEach-Object {$_.id}) -join ',') -ne $savedOrder){throw 'Reconnect remeasured or changed order'}
 Note 'Saved order survives failover; new connection returns to leader PASS.'
 # Explicit user-authorized CI diagnostic account, no real user's report.
 # Use the installed GUI and its actual confirmation dialog. Direct calls into
 # Create-Report do not exercise PowerShell event-handler scopes or the sender.
 Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
 $existing=@(Get-ChildItem -LiteralPath $script:Data -Filter 'report-*.json' | ForEach-Object Name)
 $gui=Start-Process $exe -PassThru
 $observer=$null
 function Find-EvgControl($Parent,[string]$Id){
  $condition=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::AutomationIdProperty,$Id)
  $Parent.FindFirst([Windows.Automation.TreeScope]::Descendants,$condition)
 }
 try{
  for($i=0;$i -lt 100;$i++){$gui.Refresh();if($gui.MainWindowHandle -ne 0){break};Start-Sleep -Milliseconds 150}
  $root=[Windows.Automation.AutomationElement]::FromHandle($gui.MainWindowHandle)
  $button=Find-EvgControl $root 'supportReportButton'
  if(!$button){throw 'Diagnostic button missing from installed GUI'}
  # WinForms MessageBox is a native top-level dialog, not a WPF button.
  $references=@([Windows.Automation.AutomationElement].Assembly.Location,
      [Windows.Automation.AutomationProperty].Assembly.Location, [Windows.Rect].Assembly.Location)
  Add-Type -ReferencedAssemblies $references -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Automation;

// A synchronous UIA tree read can wait behind a WPF dispatcher operation until
// the final text is already visible. Subscribe before consent and keep evidence
// from the actual status label or its progress bar while the real report runs.
public sealed class EvgProgressObserver : IDisposable {
 readonly AutomationElement root;
 readonly ManualResetEventSlim observed = new ManualResetEventSlim();
 readonly AutomationPropertyChangedEventHandler handler;
 public EvgProgressObserver(AutomationElement window) {
     root=window;
     handler=OnChange;
     var cache=new CacheRequest();
     cache.Add(AutomationElement.AutomationIdProperty);
     cache.Add(AutomationElement.NameProperty);
     using(cache.Activate()) {
         Automation.AddAutomationPropertyChangedEventHandler(root,TreeScope.Descendants,handler,
             AutomationElement.NameProperty,RangeValuePattern.ValueProperty);
     }
 }
 void OnChange(object sender,AutomationPropertyChangedEventArgs e) {
     var control=sender as AutomationElement;
     if(control==null) return;
     try {
         if(e.Property==AutomationElement.NameProperty && control.Cached.AutomationId=="supportReportStatus"
             && Convert.ToString(e.NewValue).Contains(" · шаг ")) observed.Set();
         if(e.Property==RangeValuePattern.ValueProperty && control.Cached.Name=="Ход полного анализа"
             && e.NewValue is double && (double)e.NewValue>0) observed.Set();
     } catch(ElementNotAvailableException) { }
 }
 public bool SawStep() { return observed.Wait(2000); }
 public void Dispose() {
     Automation.RemoveAutomationPropertyChangedEventHandler(root,handler);
 }
}
public static class EvgConsentTest {
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string cls,string title);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr parent,int id);
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,uint msg,IntPtr wp,IntPtr lp);
 public static bool Confirm(int expected,string title){
     IntPtr dialog=FindWindow("#32770",title);
     uint pid;GetWindowThreadProcessId(dialog,out pid);
     if(dialog==IntPtr.Zero || pid!=expected)return false;
     IntPtr yes=GetDlgItem(dialog,6);
     return yes!=IntPtr.Zero && PostMessage(yes,0xF5,IntPtr.Zero,IntPtr.Zero);
 }
}
'@
  $observer=[EvgProgressObserver]::new($root)
  $button.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
  $confirmed=$false
  for($i=0;$i -lt 40;$i++){
   $confirmed=[EvgConsentTest]::Confirm($gui.Id,'Полный анализ для разработчика')
   if($confirmed){break};Start-Sleep -Milliseconds 250
  }
  if(!$confirmed){throw 'Diagnostic consent dialog missing'}
  $timer=[Diagnostics.Stopwatch]::StartNew();$sawProgress=$false;$status=''
  do {
   Start-Sleep -Milliseconds 500
   $element=Find-EvgControl $root 'supportReportStatus'
   if($element){$status=$element.Current.Name}
   if($status -like '*шаг *'){$sawProgress=$true}
   if($status -like 'Отчёт доставлен*'){break}
   if($status -and $status -notlike '*шаг *'){throw ('GUI analysis stopped: '+$status)}
  }while($timer.Elapsed.TotalSeconds -lt 380)
  if($status -notlike 'Отчёт доставлен*'){throw ('GUI diagnostic did not finish: '+$status)}
  if(!$sawProgress -and !$observer.SawStep()){throw 'The installed GUI never exposed report progress'}
  $new=@(Get-ChildItem -LiteralPath $script:Data -Filter 'report-*.json' | Where-Object {$_.Name -notin $existing})
  if($new.Count -ne 1){throw 'Expected one new report'}
  $report=Get-Content -LiteralPath $new[0].FullName -Raw -Encoding UTF8 | ConvertFrom-Json
 }finally{
  if($observer){$observer.Dispose()}
  $null=Start-Process $exe -ArgumentList '--command','close-gui' -Wait
  if(!$gui.WaitForExit(6000)){$gui.Kill()}
 }
 if(!$report.local.discord.PSObject.Properties['gateway']){throw 'Discord probe did not complete'}
 if($report.schema -ne 2 -or $report.local.temp.status -ne 'ok'){throw ('Full report missing real file checks: schema='+$report.schema+' temp='+($report.local.temp | ConvertTo-Json -Compress))}
 if($report.network_status -ne 'ok' -or $report.checks.engine.outcome -ne 'ok' -or !$report.checks.engine.services_route){throw 'Missing verified engine observations'}
 if(@($report.checks.routes | Where-Object good).Count -lt 2){throw 'Fewer than two working carriers'}
 foreach($route in $report.checks.routes){Note ('Carrier: '+$route.id+' good='+$route.good+' Mbps='+$route.download_mbps)}
 Note ('GUI progress and packaged diagnostic upload acknowledged: '+$report.report_id)
 Assert-Estonia
 $stateHash=(Get-FileHash $script:StatePath).Hash
 $v=[version](($version -split '-')[0]);$newer=('{0}.{1}.{2}' -f $v.Major,$v.Minor,($v.Build+1));$fixture=Join-Path $output ('upgrade-fixture/Evgenium-Windows-'+$newer+'-x64-Setup.exe')
 $p=Start-Process $fixture -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOLAUNCH',('/LOG="'+(Join-Path $output 'active-upgrade.log')+'"') -Wait -PassThru
 if($p.ExitCode){throw ('Active VPN upgrade failed: '+$p.ExitCode)}
 Start-Sleep -Seconds 3;Wait-Connected;Assert-Estonia
 if((Get-FileHash $script:StatePath).Hash -cne $stateHash){throw 'Active update changed token/key/device'}
 Note 'Active VPN update: token preserved, tunnel resumed, Estonia exit PASS.'
 $null=Disconnect-Vpn;$off=$true
 if((Exit-IP) -ne $baseline){throw 'Disconnect did not restore ordinary egress'}
 Note 'Disconnect restored ordinary egress PASS.'
}catch{
 Note ('FAIL: '+$_.Exception.Message)
 $cause=$_.Exception;while($cause){$code=if($cause -is [Net.WebException]){$cause.Status}elseif($cause -is [Net.Sockets.SocketException]){$cause.SocketErrorCode}else{''};Note ($cause.GetType().Name+' '+$code);$cause=$cause.InnerException}
 $s=Read-EngineStatus;Note ($s | ConvertTo-Json -Depth 6 -Compress)
 # Core log has no credentials/configuration. Keep only bounded recent engine errors.
 $path=Join-Path $script:EngineData 'engine.log';if(Test-Path $path){Get-Content $path -Tail 35 -Encoding UTF8 | ForEach-Object {Note $_}}
 throw
}finally{
 Remove-Item Env:EVG_WINDOWS_E2E_TOKEN -ErrorAction SilentlyContinue
 try{$null=Disconnect-Vpn;$off=$true}finally{if($armed -and $off){Unregister-ScheduledTask -TaskName $task -Confirm:$false}}
 if($off){$p=Start-Process (Join-Path $app 'unins000.exe') -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru;if($p.ExitCode){throw 'Final uninstall failed'}}
}
$afterDns=@(Get-DnsClientServerAddress | Where-Object {$_.ServerAddresses.Count} | ForEach-Object {"$($_.InterfaceIndex):$($_.AddressFamily):$($_.ServerAddresses -join ',')"} | Sort-Object)
$afterRoutes=@(Get-NetRoute -DestinationPrefix '0.0.0.0/0' | ForEach-Object {"$($_.InterfaceIndex):$($_.NextHop):$($_.RouteMetric)"} | Sort-Object)
if(($beforeDns -join "`n") -cne ($afterDns -join "`n")){throw 'DNS settings not restored'}
if(($beforeRoutes -join "`n") -cne ($afterRoutes -join "`n")){throw 'Default routes not restored'}
if((Get-Service $script:EngineService -ErrorAction SilentlyContinue) -or (Test-Path $script:AppRoot)){throw 'Uninstall left private state or service'}
Note 'Original DNS/routes and complete removal PASS.'
