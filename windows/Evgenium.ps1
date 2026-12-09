param([string]$Command = 'gui', [string]$ExpectedSid = '', [string]$ResultId = '', [string]$ExecutableDirectory = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$global:EvgeniumExitCode = 0
$script:Version = '0.3.2'
$script:OperationMessage = ''
$global:EvgeniumInstallerStarted = $false
$script:GuiPumpActive = $false
$script:Api = 'https://connect.velikiievgenius.com'
$script:Manifest = 'https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/windows/stable.json'
$script:Manifests = @{
    stable       = 'https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/windows/stable.json'
    experimental = 'https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/windows/experimental.json'
}
$script:AppRoot = Join-Path $env:LOCALAPPDATA 'EvgeniumNetwork'
$script:Data = Join-Path $script:AppRoot 'private'
$script:Sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$script:StatePath = Join-Path $script:Data 'state.json'
$script:EngineService = 'EvgeniumNetworkEngine'
$script:EngineData = Join-Path (Join-Path $env:ProgramData 'EvgeniumNetwork') $script:Sid
$script:PolicyPath = Join-Path $script:Data 'policy.json'
$script:OptionsPath = Join-Path $script:Data 'options.json'
$script:BillingPath = Join-Path $script:Data 'billing.json'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Security

function Protect-Directory([string]$Path) {
    Assert-NoReparse $Path
    if (!(Test-Path -LiteralPath $Path)) { $null = New-Item -ItemType Directory -Path $Path -Force }
    # Set-Acl in Windows PowerShell can copy SACL/owner sections and demand
    # SeSecurityPrivilege even for a user-owned directory. Persist only the
    # access rules modified below; never grant audit privileges to the user.
    $acl = New-Object Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true, $false)
    foreach ($sid in @($script:Sid, 'S-1-5-18', 'S-1-5-32-544')) {
        $identity = New-Object Security.Principal.SecurityIdentifier($sid)
        $rule = New-Object Security.AccessControl.FileSystemAccessRule($identity, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
        $acl.AddAccessRule($rule)
    }
    [IO.Directory]::SetAccessControl($Path, $acl)
}
function Assert-NoReparse([string]$Path) {
    $current = [IO.Path]::GetFullPath($Path)
    while ($current) {
        if ((Test-Path -LiteralPath $current) -and ((Get-Item -LiteralPath $current -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Папка приложения содержит ссылку. Выберите обычную папку.' }
        $parent = [IO.Path]::GetDirectoryName($current)
        if ($parent -eq $current) { break }; $current = $parent
    }
}
function Protect-EngineDirectory {
    if (!(Is-Admin)) {throw 'Для подготовки службы нужны права администратора.'}
    $root=Join-Path $env:ProgramData 'EvgeniumNetwork'
    foreach($path in @($root,$script:EngineData)) {
        Assert-NoReparse $path
        if(!(Test-Path -LiteralPath $path)){$null=New-Item -ItemType Directory -Path $path -Force}
        $acl=New-Object Security.AccessControl.DirectorySecurity
        $acl.SetAccessRuleProtection($true,$false)
        $admin=New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')
        $acl.SetOwner($admin)
        foreach($sid in @('S-1-5-18','S-1-5-32-544')) {
            $identity=New-Object Security.Principal.SecurityIdentifier($sid)
            $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($identity,'FullControl','ContainerInherit,ObjectInherit','None','Allow')))
        }
        $reader=if($path -eq $root){'S-1-5-32-545'}else{$script:Sid}
        $identity=New-Object Security.Principal.SecurityIdentifier($reader)
        $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($identity,'ReadAndExecute','ContainerInherit,ObjectInherit','None','Allow')))
        [IO.Directory]::SetAccessControl($path, $acl)
    }
}
function Read-State {
    Assert-NoReparse $script:StatePath
    if (Test-Path -LiteralPath $script:StatePath) {
        try { return (Get-Content -LiteralPath $script:StatePath -Raw -Encoding UTF8 | ConvertFrom-Json) }
        catch { throw 'Локальные настройки повреждены. Не публикуйте этот файл: он содержит защищённые учётные данные.' }
    }
    return [pscustomobject]@{schema=1;device=([Guid]::NewGuid().ToString('N'));name='';token='';private_key='';profile=$null}
}
function Save-State($State) {
    Assert-NoReparse $script:Data; Protect-Directory $script:Data
    $temporary = Join-Path $script:Data ([Guid]::NewGuid().ToString('N') + '.tmp')
    try { [IO.File]::WriteAllText($temporary, ($State | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false))); Move-Item -LiteralPath $temporary -Destination $script:StatePath -Force }
    finally { if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force } }
}
function Seal([string]$Value) {
    return [Convert]::ToBase64String([Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::UTF8.GetBytes($Value), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser))
}
function Unseal([string]$Value) {
    return [Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect([Convert]::FromBase64String($Value), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser))
}
function Get-EvgProp($Object, [string]$Name, $Default = $null) {
    if ($null -eq $Object) { return $Default }
    if ($Object -is [Collections.IDictionary]) {
        if ($Object.Contains($Name)) { return $Object[$Name] }
        return $Default
    }
    if ($Object.PSObject -and $Object.PSObject.Properties[$Name]) {
        return $Object.$Name
    }
    return $Default
}
function Read-HttpErrorDetail($Exception) {
    $detail = @{ status = 0; error = ''; message = ''; billing = $null; raw = '' }
    $errorInfo = $Exception
    while ($errorInfo -and $errorInfo -isnot [Net.WebException]) { $errorInfo = $errorInfo.InnerException }
    if ($errorInfo -and $errorInfo.Response) {
        $response = $errorInfo.Response
        try {
            if ($response -is [Net.HttpWebResponse]) { $detail.status = [int]$response.StatusCode }
            try {
                $stream = $response.GetResponseStream()
                if ($null -ne $stream) {
                    $reader = New-Object IO.StreamReader($stream, [Text.Encoding]::UTF8, $true)
                    try { $detail.raw = $reader.ReadToEnd() }
                    finally { $reader.Dispose() }
                }
            } catch {}
            if ($detail.raw) {
                try {
                    $parsed = $detail.raw | ConvertFrom-Json
                    if ($parsed) {
                        foreach ($key in @('error', 'code', 'reason')) {
                            $val = [string](Get-EvgProp $parsed $key '')
                            if ($val) { $detail.error = $val; break }
                        }
                        $detail.message = [string](Get-EvgProp $parsed 'message' '')
                        $detail.billing = Get-EvgProp $parsed 'billing' $null
                    }
                } catch {}
            }
        } finally {
            $response.Dispose()
        }
    }
    return $detail
}
function Clear-BillingCache {
    if (Test-Path -LiteralPath $script:BillingPath) {
        Assert-NoReparse $script:BillingPath
        Remove-Item -LiteralPath $script:BillingPath -Force
    }
}
function Save-BillingCache([string]$Device, $Billing) {
    if ($null -eq $Billing) {
        Clear-BillingCache
        return
    }
    Assert-NoReparse $script:Data
    Protect-Directory $script:Data
    Assert-NoReparse $script:BillingPath
    $payload = @{
        schema     = 1
        device     = $Device
        fetched_at = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        billing    = $Billing
    }
    $temporary = Join-Path $script:Data ([Guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [IO.File]::WriteAllText($temporary, ($payload | ConvertTo-Json -Depth 10 -Compress), (New-Object Text.UTF8Encoding($false)))
        Move-Item -LiteralPath $temporary -Destination $script:BillingPath -Force
    } finally {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
    }
}
function Get-CachedBilling($State = $null) {
    if ($null -eq $State) { $State = Read-State }
    $tok = Get-EvgProp $State 'token' ''
    $dev = [string](Get-EvgProp $State 'device' '')
    if (!$tok -or !$dev) {
        Clear-BillingCache
        return $null
    }
    if (!(Test-Path -LiteralPath $script:BillingPath)) { return $null }
    Assert-NoReparse $script:BillingPath
    try {
        $cached = Get-Content -LiteralPath $script:BillingPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if (!$cached) { return $null }
        $cachedDevice = [string](Get-EvgProp $cached 'device' '')
        $billing = Get-EvgProp $cached 'billing' $null
        if ($cachedDevice -cne $dev -or $null -eq $billing) {
            Clear-BillingCache
            return $null
        }
        if ($null -eq (Get-EvgProp $billing 'tariff' $null) -and $null -eq (Get-EvgProp $billing 'status' $null)) {
            return $null
        }
        return $billing
    } catch {
        return $null
    }
}
function Get-BillingCacheAge($State = $null) {
    if ($null -eq $State) { $State = Read-State }
    $dev = [string](Get-EvgProp $State 'device' '')
    if (!$dev -or !(Test-Path -LiteralPath $script:BillingPath)) { return [long]::MaxValue }
    Assert-NoReparse $script:BillingPath
    try {
        $cached = Get-Content -LiteralPath $script:BillingPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if (!$cached -or ([string](Get-EvgProp $cached 'device' '')) -cne $dev) { return [long]::MaxValue }
        if ($null -eq (Get-EvgProp $cached 'billing' $null)) { return [long]::MaxValue }
        $fetchedAt = [long](Get-EvgProp $cached 'fetched_at' 0)
        if ($fetchedAt -le 0) { return [long]::MaxValue }
        return [Math]::Max([long]0, ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() - $fetchedAt))
    } catch {
        return [long]::MaxValue
    }
}
function Request-BillingStatus([string]$Token, [string]$Device, [string]$ApiBase = $script:Api) {
    if (!$Token -or !$Device) { return $null }
    if ($ApiBase) { $script:Api = $ApiBase }
    $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $csrf = Get-EvgSessionCsrf $session
    $bodyJson = (@{ token = $Token; device = $Device } | ConvertTo-Json -Compress)
    $reply = Invoke-EvgApiJson $session '/api/billing' 10 $csrf ([Text.Encoding]::UTF8.GetBytes($bodyJson))
    if (!$reply -or !(Get-EvgProp $reply 'ok' $false)) { throw 'Сервер отклонил запрос статуса тарифа.' }
    $billing = Get-EvgProp $reply 'billing' $null
    if ($null -eq $billing) { throw 'Сервер не вернул данные тарифа.' }
    return $billing
}
function Get-BillingStatus([switch]$Force) {
    $state = Read-State
    if (!$state.token -or !$state.device) {
        Clear-BillingCache
        return $null
    }
    if (!$Force) {
        $cached = Get-CachedBilling $state
        if ($null -ne $cached -and (Get-BillingCacheAge $state) -lt 60) {
            return $cached
        }
    }
    $tokenPlain = $null
    try {
        $tokenPlain = Unseal $state.token
        $billing = Request-BillingStatus $tokenPlain $state.device $script:Api
        Save-BillingCache $state.device $billing
        return $billing
    } catch {
        $detail = Read-HttpErrorDetail $_.Exception
        if ($detail.billing) { Save-BillingCache $state.device $detail.billing }
        if ($detail.status -eq 401) { throw 'Токен недействителен или доступ отозван. Проверьте токен.' }
        if ($detail.status -eq 429) { throw 'Слишком много попыток. Подождите несколько минут.' }
        if ($detail.status -eq 403) {
            $errCode = ([string]$detail.error).ToLowerInvariant()
            if ($errCode -in @('billing_disabled', 'disabled_by_admin', 'access_disabled')) {
                throw 'Доступ к VPN отключён администратором.'
            }
            if ($errCode -in @('tariff_expired', 'suspended_calendar', 'suspended_unpaid', 'billing_suspended')) {
                throw 'Срок действия тарифа истёк. Доступ к VPN приостановлен.'
            }
            if ($errCode -eq 'request_rejected') {
                throw 'Сервер отклонил запрос сессии. Повторите попытку.'
            }
            throw 'Доступ к VPN ограничен сервером. Проверьте статус тарифа.'
        }
        throw
    } finally {
        $tokenPlain = $null
    }
}
function Invoke-ZapretCleanup {
    $root=Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'EvgeniumNetwork'
    $python=Join-Path $root 'port-runtime\pythonw.exe'
    $tool=Join-Path $root 'zapret_cleanup.py'
    foreach($path in @($python,$tool,(Join-Path $root 'flowseal-catalog.json'))){
        Assert-NoReparse $path
        if(![IO.File]::Exists($path)){throw 'Компонент очистки отсутствует. Обновите установленное приложение.'}
    }
    try {
        $p=Start-Process -FilePath $python -ArgumentList ('-I -B "'+$tool+'"') -Verb RunAs -WorkingDirectory $root -PassThru
    }catch{throw 'Поиск отменён или Windows не предоставила доступ.'}
    try {
        while(!$p.WaitForExit(125)){[EvgeniumDesktop]::PumpEvents()}
        switch($p.ExitCode){
            0 {return 'Очистка Flowseal завершена.'}
            2 {return 'Удаление отменено.'}
            3 {return 'Подтверждённых компонентов Flowseal не обнаружено.'}
            4 {return 'Некоторые компоненты остались. Подробности показаны в окне очистки.'}
            default {throw 'Проверка Flowseal прервана.'}
        }
    }finally{$p.Dispose()}
}
function Is-Admin { return (New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
function Invoke-Elevated([string]$Action) {
    if ($ExpectedSid -and $ExpectedSid -ne $script:Sid) { throw 'Подтвердите UAC своей учётной записью: токен защищён для текущего пользователя.' }
    if (Is-Admin) { return $false }
    $exe = Join-Path $ExecutableDirectory 'Evgenium.exe'
    if (!(Test-Path -LiteralPath $exe)) { throw 'Файлы приложения повреждены. Повторно запустите установщик.' }
    Protect-Directory $script:Data
    $id=[Guid]::NewGuid().ToString('N'); $reply=Join-Path $script:Data ('operation-'+$id+'.json')
    try {
        try {
            $process = Start-Process -FilePath $exe -ArgumentList @('--command', $Action, '--expected-sid', $script:Sid, '--result-id', $id) -Verb RunAs -PassThru
            while (!$process.HasExited) { if ($Command -eq 'gui') { [EvgeniumDesktop]::PumpEvents() }; Start-Sleep -Milliseconds 100; $process.Refresh() }
        } catch { throw 'Для управления VPN нужно подтвердить запрос Windows. Действие отменено.' }
        if (Test-Path -LiteralPath $reply) {
            Assert-NoReparse $reply
            $result=Get-Content -LiteralPath $reply -Raw -Encoding UTF8 | ConvertFrom-Json
            if (!$result.ok) { throw $result.message }
            $script:OperationMessage=[string]$result.message
        } elseif ($process.ExitCode -ne 0) { throw 'Операция не выполнена. Подтвердите UAC своей учётной записью Windows и повторите попытку.' }
        if ($process.ExitCode -ne 0) { throw 'Операция не завершена. Повторите попытку.' }
    } finally { if (Test-Path -LiteralPath $reply) { Remove-Item -LiteralPath $reply -Force } }
    return $true
}
function Check-Key([string]$Key) {
    if ($Key -notmatch '^[A-Za-z0-9+/]{43}=$') { return $false }
    $bytes=[Convert]::FromBase64String($Key)
    return ($bytes.Length -eq 32 -and [Convert]::ToBase64String($bytes) -ceq $Key -and @($bytes | Where-Object { $_ -ne 0 }).Count -gt 0)
}
function Get-EvgPump {
    if ($script:GuiPumpActive) { return [Action]{ [EvgeniumDesktop]::PumpEvents() } }
    return $null
}
function Validate-Profile($Profile) {
    if (!$Profile -or $Profile.schema -ne 1 -or !(Check-Key $Profile.public_key) -or $Profile.endpoint -ne '195.209.211.163:51820' -or $Profile.mtu -ne 1280) { throw 'Сервер вернул неподдерживаемый профиль. VPN не включён.' }
    $address=[string]$Profile.address
    if ($address -match '^10\.78\.0\.[01]/32$' -or $address -eq '10.78.255.255/32') { throw 'Сервер вернул неподдерживаемый профиль. VPN не включён.' }
    if ($address -notmatch '^10\.78\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})/32$' -or [int]$Matches[1] -gt 255 -or [int]$Matches[2] -gt 255) { throw 'Сервер вернул неподдерживаемый профиль. VPN не включён.' }
    if ((@($Profile.dns) -join ',') -ne '1.1.1.1,1.0.0.1' -or (@($Profile.allowed_ips).Count -ne 2 -or @($Profile.allowed_ips) -cnotcontains '0.0.0.0/0' -or @($Profile.allowed_ips) -cnotcontains '::/0')) { throw 'Профиль не содержит ожидаемую защиту трафика и DNS.' }
}
function Enroll($State) {
    if (!$State.token) { throw 'Сначала введите токен клиента.' }
    if (!$State.private_key) { $State.private_key = Seal ((Invoke-Engine 'keygen' | ConvertFrom-Json).private_key) }
    $private = Unseal $State.private_key
    $public = Invoke-Engine 'pubkey' $private
    if (!(Check-Key $public)) { throw 'Не удалось создать ключ устройства.' }
    $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    try {
        $csrf = Get-EvgSessionCsrf $session
        $body = @{token=(Unseal $State.token);device=$State.device;name=$State.name;public_key=$public} | ConvertTo-Json -Compress
        $reply=Invoke-EvgApiJson $session '/api/enroll' 25 $csrf ([Text.Encoding]::UTF8.GetBytes($body))
        if (!$reply.ok) { throw 'Отказ регистрации.' }
        Validate-Profile $reply.profile
        $State.profile=$reply.profile; $State.name=$reply.profile.device_name; Save-State $State
        $replyBilling = Get-EvgProp $reply 'billing' $null
        if ($null -ne $replyBilling) { Save-BillingCache $State.device $replyBilling }
        else { $null = Get-CachedBilling $State }
    } catch {
        $detail = Read-HttpErrorDetail $_.Exception
        $status = [int]$detail.status
        if ($detail.billing -and (Read-State).device -ceq $State.device) { Save-BillingCache $State.device $detail.billing }
        if ($status -eq 401) { throw 'Токен недействителен или доступ отозван. Проверьте токен.' }
        if ($status -eq 403) {
            $errCode = ([string]$detail.error).ToLowerInvariant()
            if ($errCode -in @('billing_disabled', 'disabled_by_admin', 'access_disabled')) {
                throw 'Доступ к VPN отключён администратором.'
            }
            if ($errCode -in @('tariff_expired', 'suspended_calendar', 'suspended_unpaid', 'billing_suspended')) {
                throw 'Срок действия тарифа истёк. Доступ к VPN приостановлен.'
            }
            if ($errCode -eq 'request_rejected') {
                throw 'Сервер отклонил запрос сессии. Повторите попытку.'
            }
            throw 'Доступ к VPN ограничен сервером. Проверьте статус тарифа.'
        }
        if ($status -eq 409) { throw 'Конфликт регистрации устройства. Повторите настройку токена.' }
        if ($status -eq 429) { throw 'Слишком много попыток. Подождите несколько минут.' }
        throw 'Сервер регистрации недоступен или отклонил запрос. Проверьте обычный интернет и токен; повторите подключение.'
    } finally { $body=$null; $private=$null }
    return $State
}

function Invoke-Engine([string]$Arguments, [string]$InputText = '') {
    $exe=Join-Path $ExecutableDirectory 'EvgeniumEngine.exe'
    if (!(Test-Path -LiteralPath $exe)) { throw 'Сетевое ядро не найдено. Повторно запустите установщик.' }
    $result=[EvgeniumProcess]::Run($exe,$Arguments,$InputText,30000,(Get-EvgPump))
    if ($result.ExitCode -ne 0) { throw ('Сетевое ядро: '+$result.Error) }
    return $result.Output
}
function Read-EngineStatus {
    $path=Join-Path $script:EngineData 'status.json'
    if (Test-Path -LiteralPath $path) {
        Assert-NoReparse $path
        try {
            $value=Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
            if (!$value.PSObject.Properties['config_revision']) {$value | Add-Member -NotePropertyName config_revision -NotePropertyValue ''}
            return $value
        } catch {}
    }
    return [pscustomobject]@{state='disconnected';message='VPN отключён.';ranking=@();route='';protected=$false;updated=0;restarts=0}
}
function Tunnel-Running {
    $s=Get-Service -Name $script:EngineService -ErrorAction SilentlyContinue
    return ($s -and $s.Status -eq 'Running')
}
function Get-LAN {
    $default=@(Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue |
        Where-Object {$null -ne $_}) |
        Where-Object {
            $alias = if ($_.PSObject.Properties['InterfaceAlias']) { $_.InterfaceAlias } else { '' }
            $stateOk = (-not $_.PSObject.Properties['State']) -or ($_.State -eq 'Alive')
            $alias -ne 'EvgeniumTunnel' -and $stateOk
        } |
        Sort-Object @{Expression={[uint64]$_.RouteMetric+[uint64]$_.InterfaceMetric}},@{Expression={if($_.NextHop -ne '0.0.0.0'){0}else{1}}} |
        Select-Object -First 1
    if (!$default) { return @() }
    return @(Get-NetIPAddress -InterfaceIndex $default.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {$null -ne $_ -and $_.IPAddress -notmatch '^(127\.|169\.254\.)'} |
        ForEach-Object {$_.IPAddress+'/'+$_.PrefixLength})
}
function Write-EngineConfig([switch]$Repair) {
    $state=Read-State
    Validate-Profile $state.profile
    Protect-EngineDirectory
    $script:ConfigRevision=[Guid]::NewGuid().ToString('N')
    $config=@{schema=1;revision=$script:ConfigRevision;owner=$script:Sid;private_key=(Unseal $state.private_key);profile=$state.profile;policy=(Read-Policy);lan=@(Get-LAN);reset_rating=[bool]$Repair}
    # Only the engine's whitelist is serialized; enrollment metadata cannot add
    # arbitrary Xray options, executables, endpoints or routing rules.
    $config.profile=@{schema=1;public_key=$state.profile.public_key;endpoint=$state.profile.endpoint;address=$state.profile.address;mtu=$state.profile.mtu}
    $text=$config | ConvertTo-Json -Depth 10
    $null=Invoke-Engine 'validate' $text
    $path=Join-Path $script:EngineData 'engine.json'; $tmp=Join-Path $script:EngineData ([Guid]::NewGuid().ToString('N')+'.tmp')
    try { [IO.File]::WriteAllText($tmp,$text,(New-Object Text.UTF8Encoding($false))); $acl=Get-Acl -LiteralPath $tmp;$acl.SetOwner((New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')));[IO.File]::SetAccessControl($tmp, $acl);Move-Item -LiteralPath $tmp -Destination $path -Force }
    finally { $config.private_key=$null; $text=$null; if (Test-Path -LiteralPath $tmp) {Remove-Item -LiteralPath $tmp -Force} }
}
function Connect-Vpn([switch]$Repair) {
    $operation=if ($Repair) {'repair'} else {'on'}
    if (Invoke-Elevated $operation) { return $script:OperationMessage }
    Protect-Directory $script:Data
    $state=Read-State
    if (!$state.token) { throw 'Сначала введите токен клиента.' }
    # Enroll again only when needed. An offline server cannot prevent repair of
    # an already issued device, and an invalid new token never enables a tunnel.
    if (!$state.profile -or !$state.private_key) { $null=Enroll $state }
    Write-EngineConfig -Repair:$Repair
    $null=Invoke-Engine ('install '+$script:Sid)
    $attempts=if($Repair){240}else{80}
    for ($i=0;$i -lt $attempts;$i++) {
        $status=Read-EngineStatus
        if ($status.state -eq 'connected' -and $status.config_revision -eq $script:ConfigRevision -and $status.updated -ge [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()-15) {
            if($Repair){
                Repair-EvgAdapterDns
                return (Repair-EvgWindowsPath)
            }
            try {$abandoned=Get-EvgRefusedProxy} catch {$abandoned=$null}
            if($abandoned){return (Repair-EvgWindowsPath)}
            return $status.message
        }
        if ($status.state -eq 'error' -and $status.config_revision -eq $script:ConfigRevision) { throw $status.message }
        if ($Command -eq 'gui' -or $Command -eq 'widget') { [EvgeniumDesktop]::PumpEvents() }
        Start-Sleep -Milliseconds 250
    }
    return 'VPN продолжает подключение и автоматическое восстановление. Защищённый трафик блокируется до связи с Эстонией.'
}
function Disconnect-Vpn {
    if (Invoke-Elevated 'off') { return }
    $null=Invoke-Engine 'remove'
    Restore-EvgProxy
    if (Test-Path -LiteralPath $script:EngineData) {
        $old=Read-EngineStatus
        foreach($name in @('engine.json','core.json','control.key')){$path=Join-Path $script:EngineData $name;if(Test-Path -LiteralPath $path){Assert-NoReparse $path;Remove-Item -LiteralPath $path -Force}}
        $old.state='disconnected';$old.protected=$false;$old.message='VPN отключён.'
        [IO.File]::WriteAllText((Join-Path $script:EngineData 'status.json'),($old | ConvertTo-Json -Depth 8),(New-Object Text.UTF8Encoding($false)))
    }
    return 'VPN отключён. Обычное подключение восстановлено.'
}
function Set-Token([string]$Token, [string]$Name) {
    $Token=$Token.Trim()
    if ($Token -notmatch '^EVN1-[A-Za-z0-9_-]{43}$') { throw 'Ожидается полный токен EVN1-…' }
    if (Tunnel-Running) { throw 'Отключите VPN перед изменением токена.' }
    if (!$Name.Trim()) {$Name=''}
    if ($Name.Length -gt 64 -or $Name -match '\p{C}') { throw 'Имя устройства должно содержать не больше 64 символов.' }
    $state=Read-State
    $tokenChanged = [bool]($state.token -and (Unseal $state.token) -ne $Token)
    if ($tokenChanged) { $state=[pscustomobject]@{schema=1;device=([Guid]::NewGuid().ToString('N'));name=$Name;token='';private_key='';profile=$null} }
    $state.token=Seal $Token; $state.name=$Name
    # The user's old saved token is preserved if verification fails.
    $null=Enroll $state
    if ($tokenChanged -and $null -eq (Get-CachedBilling $state)) { Clear-BillingCache }
}
function Rename-Device([string]$Name) {
    $Name=$Name.Normalize([Text.NormalizationForm]::FormC).Trim()
    if (!$Name -or $Name.Length -gt 64 -or $Name -match '\p{C}') {throw 'Имя устройства должно содержать от 1 до 64 символов.'}
    $state=Read-State; $state.name=$Name; $null=Enroll $state
}
function Assert-SafeTree([string]$Path) {
    Assert-NoReparse $Path
    if (Test-Path -LiteralPath $Path -PathType Container) {
        foreach ($child in Get-ChildItem -LiteralPath $Path -Force) {
            if ($child.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Папка приложения содержит ссылку. Удаление остановлено, чтобы сохранить посторонние данные.' }
            if ($child.PSIsContainer) { Assert-SafeTree $child.FullName }
        }
    }
}
function Uninstall-App {
    if (Invoke-Elevated 'uninstall') {return}
    $null=Invoke-Engine 'uninstall-all'
    Restore-EvgProxy
    $profiles=Get-CimInstance Win32_UserProfile | Where-Object {!$_.Special -and $_.SID -match '^S-1-5-21-' -and $_.LocalPath}
    foreach($profile in $profiles){
        $root=Join-Path $profile.LocalPath 'AppData\Local\EvgeniumNetwork'
        $startupDir=Join-Path $profile.LocalPath 'AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup'
        $startup=Join-Path $startupDir 'EvgeniumVPN.lnk'
        $legacyStartup=Join-Path $startupDir 'Evgenium Network.lnk'
        foreach($path in @($root,$startup,$legacyStartup)){if(Test-Path -LiteralPath $path){Assert-SafeTree $path;Remove-Item -LiteralPath $path -Recurse -Force}}
    }
    $root=Join-Path $env:ProgramData 'EvgeniumNetwork'
    if(Test-Path -LiteralPath $root){Assert-SafeTree $root;Remove-Item -LiteralPath $root -Recurse -Force}
}
function Prepare-App {
    if (!(Is-Admin)) {throw 'Установщик должен запуститься с правами администратора.'}
    # Prepare only our own directory and validate the bundled engine. Enrollment
    # and routes wait for a token; no Windows audit/user privileges are changed.
    Protect-EngineDirectory
    Self-Test
    foreach($file in @('xray.exe','wintun.dll')) {
        if(!(Test-Path -LiteralPath (Join-Path $ExecutableDirectory $file))){throw ('Отсутствует компонент '+$file)}
    }
}
function Self-Test {
    Validate-Profile ([pscustomobject]@{schema=1;public_key='AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE=';endpoint='195.209.211.163:51820';address='10.78.0.2/32';dns=@('1.1.1.1','1.0.0.1');mtu=1280;allowed_ips=@('0.0.0.0/0','::/0')})
    $null=Invoke-Engine 'selftest'
}
function Compare-SemVer([string]$A, [string]$B) {
    $pattern = '^(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?:-([A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*))?$'
    if ($A -notmatch $pattern) { throw ('Некорректная версия: ' + $A) }
    $aMaj = [int]$Matches[1]; $aMin = [int]$Matches[2]; $aPat = [int]$Matches[3]; $aPre = [string]$Matches[4]
    if ($B -notmatch $pattern) { throw ('Некорректная версия: ' + $B) }
    $bMaj = [int]$Matches[1]; $bMin = [int]$Matches[2]; $bPat = [int]$Matches[3]; $bPre = [string]$Matches[4]
    foreach ($pair in @(@($aMaj,$bMaj),@($aMin,$bMin),@($aPat,$bPat))) {
        if ($pair[0] -gt $pair[1]) { return 1 }
        if ($pair[0] -lt $pair[1]) { return -1 }
    }
    if (!$aPre -and !$bPre) { return 0 }
    if (!$aPre) { return 1 }
    if (!$bPre) { return -1 }
    $aParts = @($aPre.Split('.')); $bParts = @($bPre.Split('.'))
    $limit = [Math]::Min($aParts.Count, $bParts.Count)
    for ($i = 0; $i -lt $limit; $i++) {
        $x = [string]$aParts[$i]; $y = [string]$bParts[$i]
        if ($x -ceq $y) { continue }
        $xNum = $x -match '^\d+$'; $yNum = $y -match '^\d+$'
        if ($xNum -and $yNum) {
            $xLen = $x.TrimStart('0').Length; $yLen = $y.TrimStart('0').Length
            if ($xLen -ne $yLen) { return $(if ($xLen -gt $yLen) { 1 } else { -1 }) }
            return [Math]::Sign([string]::CompareOrdinal($x.TrimStart('0'), $y.TrimStart('0')))
        }
        if ($xNum) { return -1 }
        if ($yNum) { return 1 }
        return [Math]::Sign([string]::CompareOrdinal($x, $y))
    }
    if ($aParts.Count -gt $bParts.Count) { return 1 }
    if ($aParts.Count -lt $bParts.Count) { return -1 }
    return 0
}
function Validate-Manifest($Manifest, [string]$ExpectedChannel = '') {
    if (!$Manifest -or $Manifest.schema -ne 2 -or [string]$Manifest.version -notmatch '^\d{1,3}\.\d{1,3}\.\d{1,3}(?:-[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*)?$') { throw 'Некорректный манифест обновления.' }
    if ($ExpectedChannel -eq 'stable') {
        if ($Manifest.version -match '-') { throw 'Стабильный канал не может содержать тестовую версию.' }
        if ($Manifest.PSObject.Properties['prerelease'] -and [bool]$Manifest.prerelease) { throw 'Стабильный канал не может содержать тестовую сборку.' }
        if ($Manifest.PSObject.Properties['channel'] -and $Manifest.channel -cne 'stable') { throw 'Манифест не относится к стабильному каналу.' }
    } elseif ($ExpectedChannel -eq 'experimental') {
        if ($Manifest.PSObject.Properties['channel'] -and $Manifest.channel -cne 'experimental') { throw 'Манифест не относится к экспериментальному каналу.' }
    }
    $base='https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v' + $Manifest.version + '/Evgenium-Windows-' + $Manifest.version + '-x64'
    if ($Manifest.installer_url -cne ($base+'-Setup.exe') -or $Manifest.installer_sha256 -notmatch '^[a-f0-9]{64}$' -or $Manifest.installer_size -lt 100000 -or $Manifest.installer_size -gt 100MB) { throw 'Манифест не содержит проверенный установщик EvgeniumVPN.' }
}
function Assert-Installer([string]$Path,$Manifest,[string]$ExpectedChannel = '') {
    Validate-Manifest $Manifest $ExpectedChannel
    if((Get-Item -LiteralPath $Path).Length -ne $Manifest.installer_size -or (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Manifest.installer_sha256){throw 'Контрольная сумма обновления не совпала. Текущая версия сохранена.'}
}
function Start-VerifiedInstaller($Manifest, $Window = $null, [string]$ExpectedChannel = '') {
    Validate-Manifest $Manifest $ExpectedChannel
    Assert-NoReparse $script:AppRoot; Protect-Directory $script:AppRoot
    $downloads=Join-Path $script:AppRoot 'updates'; Protect-Directory $downloads
    # A new private directory prevents substitution of a predictable download path.
    $stage=Join-Path $downloads ([Guid]::NewGuid().ToString('N')); Protect-Directory $stage
    $installer=Join-Path $stage 'Setup.exe'; $started=$false
    try {
        $pump = Get-EvgPump
        $onProgress = $null
        if ($null -ne $Window) {
            $verLabel = [string]$Manifest.version
            $onProgress = [Action[long,long]]{
                param([long]$downloaded, [long]$total)
                if ($total -gt 0) {
                    $pct = [int][Math]::Min(100, [Math]::Floor(($downloaded * 100.0) / $total))
                    $doneMb = [Math]::Round($downloaded / 1MB, 1)
                    $totalMb = [Math]::Round($total / 1MB, 1)
                    $Window.SetUpdateStatus(('Загружаю обновление ' + $verLabel + ': ' + $pct + '% (' + $doneMb + ' / ' + $totalMb + ' МБ)…'), $pct)
                } else {
                    $doneMb = [Math]::Round($downloaded / 1MB, 1)
                    $Window.SetUpdateStatus(('Загружаю обновление ' + $verLabel + ': ' + $doneMb + ' МБ…'), -2)
                }
            }.GetNewClosure()
        }
        [EvgeniumHttp]::DownloadFile($Manifest.installer_url, $installer, 180000, $onProgress, $pump)
        if ($null -ne $Window) { $Window.SetUpdateStatus('Проверяю подлинность установщика…', -2) }
        Assert-Installer $installer $Manifest $ExpectedChannel
        $null=Start-Process -FilePath $installer -ArgumentList '/SILENT','/SUPPRESSMSGBOXES','/NORESTART' -PassThru
        $started=$true; $global:EvgeniumInstallerStarted=$true
    } finally {
        if (!$started) {
            if ($null -ne $Window) { $Window.SetUpdateStatus('', -1) }
            if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
        }
    }
}
function Update-App([ValidateSet('stable','experimental')][string]$Channel = 'stable', [switch]$InstallCurrent, $Window = $null) {
    $uri=$script:Manifests[$Channel]
    if (!$uri) { throw 'Неизвестный канал обновлений.' }
    try {
        if ($null -ne $Window) {
            $channelLabel = if ($Channel -eq 'experimental') { 'экспериментальный' } else { 'стабильный' }
            $Window.SetUpdateStatus(('Проверяю обновления (' + $channelLabel + ' канал)…'), -2)
        }
        $raw=[EvgeniumHttp]::GetString($uri, 20000, $true, (Get-EvgPump))
        $manifest=$raw | ConvertFrom-Json
        Validate-Manifest $manifest $Channel
        $cmp = Compare-SemVer ([string]$manifest.version) $script:Version
        if ($cmp -lt 0) { throw ('Установлена более новая версия (' + $script:Version + '), чем доступная в канале (' + $manifest.version + '). Понижение версии отменено.') }
        if (!$InstallCurrent -and $cmp -eq 0) {
            if ($null -ne $Window) { $Window.SetUpdateStatus('', -1) }
            Write-Output ('Установлена актуальная версия ' + $script:Version + '.')
            return
        }
        Start-VerifiedInstaller $manifest $Window $Channel
        Write-Output 'Обновление проверено. Приложение закроется и откроется после установки. На время перезапуска VPN защищённые подключения приостановятся.'
    } finally {
        if (!$global:EvgeniumInstallerStarted -and $null -ne $Window) { $Window.SetUpdateStatus('', -1) }
    }
}
