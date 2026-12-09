function Invoke-EvgApiJson($Session,[string]$Path,[int]$Seconds,[string]$Csrf='',[byte[]]$Body=$null) {
    $proxy=if($Session.Proxy){$null}else{[Net.WebRequest]::GetSystemWebProxy()}
    $method=if($null -ne $Body){'POST'}else{'GET'}
    $pump=if(Get-Command Get-EvgPump -ErrorAction SilentlyContinue){Get-EvgPump}else{$null}
    $reply=[EvgeniumHttp]::RequestJson(($script:Api+$Path),$method,$Csrf,$Body,$Session.Cookies,$proxy,($Seconds*1000),$pump)
    if($reply.StatusCode -ne 200){throw 'Сервер отклонил запрос.'}
    return ($reply.Body | ConvertFrom-Json)
}

function Get-EvgSessionCsrf($Session) {
    try {$reply=Invoke-EvgApiJson $Session '/api/session' 6}
    catch {
        # Retry only the handshake, never the authenticated POST. No process-wide
        # proxy mutation, HTTP redirect, or physical-interface route is needed.
        $errorInfo=$_.Exception
        while($errorInfo -and $errorInfo -isnot [Net.WebException]){$errorInfo=$errorInfo.InnerException}
        if(!$errorInfo -or $errorInfo.Status -eq [Net.WebExceptionStatus]::ProtocolError){throw}
        $Session.Proxy=[Net.WebProxy]::new()
        $reply=Invoke-EvgApiJson $Session '/api/session' 12
    }
    if ($reply.csrf -notmatch '^[A-Za-z0-9_-]{20,128}$') {throw 'Сервер не подтвердил сессию.'}
    return $reply.csrf
}

function Repair-EvgAdapterDns {
    # Never select an interface by alias alone: confirm the owned TUN address.
    $address=Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'EvgeniumTunnel' -IPAddress '198.18.254.1' -ErrorAction Stop
    $dns=Get-DnsClientServerAddress -InterfaceIndex $address.InterfaceIndex -AddressFamily IPv4 -ErrorAction Stop
    if ((@($dns.ServerAddresses) -join ',') -cne '198.18.254.2') {
        Set-DnsClientServerAddress -InterfaceIndex $address.InterfaceIndex -ServerAddresses '198.18.254.2' -ErrorAction Stop
    }
    Clear-DnsClientCache -ErrorAction Stop
}

function Test-EvgWindowsPath([bool]$WithoutProxy) {
    # A cached success or a SOCKS probe would not test how desktop apps connect.
    $requests=@()
    foreach($uri in @('https://www.cloudflare.com/cdn-cgi/trace','https://discord.com/api/v10/gateway')) {
        $request=[Net.HttpWebRequest]::Create($uri)
        $request.Proxy=if($WithoutProxy){$null}else{[Net.WebRequest]::GetSystemWebProxy()}
        $request.AllowAutoRedirect=$false
        $request.KeepAlive=$false
        $request.ReadWriteTimeout=2500
        $request.CachePolicy=[Net.Cache.RequestCachePolicy]::new([Net.Cache.RequestCacheLevel]::NoCacheNoStore)
        $requests+=@{request=$request;task=$request.GetResponseAsync()}
    }
    $deadline=[Diagnostics.Stopwatch]::StartNew()
    $pump=if(Get-Command Get-EvgPump -ErrorAction SilentlyContinue){Get-EvgPump}else{$null}
    $ok=@()
    try {
        foreach($item in $requests) {
            $valid=$false
            try {
                while(!$item.task.Wait(50)) {
                    if($pump){& $pump}
                    if($deadline.ElapsedMilliseconds -ge 6000){break}
                }
                if($item.task.IsCompleted) {
                    $response=$item.task.GetAwaiter().GetResult()
                    try {
                        $buffer=New-Object byte[] 2048
                        $stream=$response.GetResponseStream()
                        $length=0
                        while($length -lt $buffer.Length) {
                            $n=$stream.Read($buffer,$length,$buffer.Length-$length)
                            if(!$n){break}
                            $length+=$n
                        }
                        if([int]$response.StatusCode -eq 200 -and $length -lt $buffer.Length) {
                            $body=[Text.Encoding]::UTF8.GetString($buffer,0,$length)
                            if($ok.Count -eq 0){$valid=$body -match '(?m)^ip=38\.180\.164\.67\r?$'}
                            else{$valid=($body | ConvertFrom-Json).url -match '^wss://gateway\.discord\.gg/?$'}
                        }
                    } finally {$response.Dispose()}
                }
            } catch {}
            $ok+=$valid
        }
    } finally {foreach($item in $requests){$item.request.Abort()}}
    return [pscustomobject]@{estonia=$ok[0];discord=$ok[1]}
}

# Retain only the previous flags and an already verified loopback endpoint.
# If the user changes proxy settings during the connection, their edit wins.
function Restore-EvgProxy {
    $path=Join-Path $script:Data 'proxy-restore.json'
    if(![IO.File]::Exists($path)){return}
    Assert-NoReparse $path
    $saved=Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
    $flags=[int]$saved.flags
    $server=[string]$saved.server
    if($flags -notin @(2,3,10,11) -or $server -notmatch '^(127(?:\.\d{1,3}){3}|\[::1\]):[1-9]\d{0,4}$'){throw 'Не удалось прочитать прежние параметры прокси.'}
    if(![EvgeniumWindowsNetwork]::ProxyIsManaged() -and [EvgeniumWindowsNetwork]::ProxyFlags() -eq (($flags -bor 1) -band (-bnot 2)) -and [EvgeniumWindowsNetwork]::ProxyServer() -ceq $server){
        [EvgeniumWindowsNetwork]::SetManualProxy($flags,$server)
    }
    Remove-Item -LiteralPath $path -Force
}

function Get-EvgRefusedProxy {
    $flags=[EvgeniumWindowsNetwork]::ProxyFlags()
    if($flags -notin @(2,3,10,11) -or [EvgeniumWindowsNetwork]::ProxyIsManaged()){return}
    $server=[EvgeniumWindowsNetwork]::ProxyServer()
    if([EvgeniumWindowsNetwork]::RefusedLocalProxy($server)){return [pscustomobject]@{flags=$flags;server=$server}}
}

function Repair-EvgWindowsPath {
    $normal=Test-EvgWindowsPath $false
    if($normal.estonia -and $normal.discord){return 'Проверено из Windows: выход через Эстонию и API Discord доступны.'}
    $direct=Test-EvgWindowsPath $true
    if(!$direct.estonia -or !$direct.discord) {
        $failed=@()
        if(!$direct.estonia){$failed+='эстонский IP'}
        if(!$direct.discord){$failed+='API Discord'}
        return ('Туннель поднят. Через сетевой адаптер Windows не удалось подтвердить: '+($failed -join ', ')+'. Подробности покажет полный анализ.')
    }
    $proxy=Get-EvgRefusedProxy
    if($normal.estonia -or $normal.discord -or !$proxy){
        return 'Через адаптер VPN Эстония и Discord доступны. Системный путь приложений отличается. Проверьте параметры прокси Windows и исключения VPN.'
    }
    $flags=$proxy.flags
    $server=$proxy.server
    # Re-read immediately before changing settings. Keep the saved address,
    # bypass list and automatic detection. Re-enable if the change did not help.
    if(![EvgeniumWindowsNetwork]::UsesManualProxy($server) -or [EvgeniumWindowsNetwork]::ProxyFlags() -ne $flags -or [EvgeniumWindowsNetwork]::ProxyServer() -cne $server){return 'Параметры прокси изменились во время проверки. Повторите восстановление.'}
    $newFlags=($flags -bor 1) -band (-bnot 2)
    $path=Join-Path $script:Data 'proxy-restore.json'
    Save-PrivateJSON $path @{flags=$flags;server=$server}
    $success=$false
    try {
        [EvgeniumWindowsNetwork]::SetManualProxy($newFlags,$server)
        $verified=Test-EvgWindowsPath $false
        $success=$verified.estonia -and $verified.discord
    } finally {
        if(!$success){Restore-EvgProxy}
    }
    if(!$success){return 'После отключения прокси проверка Windows не прошла. Изменение отменено.'}
    return 'Недоступный локальный прокси выключен. Windows подтвердила эстонский IP и доступ к Discord. При отключении VPN прежний прокси будет включён снова.'
}
