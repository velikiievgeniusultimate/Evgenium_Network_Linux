function Get-EvgSessionCsrf($Session) {
    $request=@{Uri=($script:Api+'/api/session');WebSession=$Session;UseBasicParsing=$true;MaximumRedirection=0}
    try {$reply=Invoke-RestMethod @request -TimeoutSec 6}
    catch {
        # Only replay the read-only handshake. The authenticated POST is sent once.
        if ($_.Exception.PSObject.Properties['Response'] -and $_.Exception.Response) {throw}
        $Session.Proxy=[Net.WebProxy]::new()
        $reply=Invoke-RestMethod @request -TimeoutSec 10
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
    $ok=@()
    try {
        foreach($item in $requests) {
            $valid=$false
            try {
                if($item.task.Wait([Math]::Max(0,6000-[int]$deadline.ElapsedMilliseconds))) {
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
    $flags=[EvgeniumWindowsNetwork]::ProxyFlags()
    $server=[EvgeniumWindowsNetwork]::ProxyServer()
    $manual=($flags -band 2) -ne 0
    $pac=($flags -band 4) -ne 0
    if($normal.estonia -or $normal.discord -or !$manual -or $pac -or [EvgeniumWindowsNetwork]::ProxyIsManaged() -or ![EvgeniumWindowsNetwork]::RefusedLocalProxy($server)) {
        return 'Через адаптер VPN Эстония и Discord доступны. Системный путь приложений отличается. Проверьте параметры прокси Windows и исключения VPN.'
    }
    # Re-read immediately before changing settings. Keep the saved address,
    # bypass list and automatic detection. Re-enable if the change did not help.
    if(![EvgeniumWindowsNetwork]::UsesManualProxy($server) -or [EvgeniumWindowsNetwork]::ProxyFlags() -ne $flags -or [EvgeniumWindowsNetwork]::ProxyServer() -cne $server){return 'Параметры прокси изменились во время проверки. Повторите восстановление.'}
    $newFlags=($flags -bor 1) -band (-bnot 2)
    $success=$false
    try {
        [EvgeniumWindowsNetwork]::SetManualProxy($newFlags,$server)
        $verified=Test-EvgWindowsPath $false
        $success=$verified.estonia -and $verified.discord
    } finally {
        if(!$success -and [EvgeniumWindowsNetwork]::ProxyFlags() -eq $newFlags -and [EvgeniumWindowsNetwork]::ProxyServer() -ceq $server){[EvgeniumWindowsNetwork]::SetManualProxy($flags,$server)}
    }
    if(!$success){return 'После отключения прокси проверка Windows не прошла. Изменение отменено.'}
    return 'Недоступный локальный прокси выключен. Windows подтвердила эстонский IP и доступ к Discord. Прокси можно снова включить в параметрах Windows.'
}
