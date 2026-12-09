function Snapshot-Desktop($Window) {
    $state=Read-State
    $status=Read-EngineStatus
    $running=Tunnel-Running
    if ($running -and $status.updated -lt ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds()-30)) {$status.state='recovering';$status.message='Служба отвечает с задержкой. Восстанавливаю связь…'}
    $billing=Get-CachedBilling $state
    $value=@{has_token=[bool]$state.token;device_name=$state.name;running=$running;engine=$status;policy=(Read-Policy);options=(Read-Options);routes=@(Invoke-Engine 'routes' | ConvertFrom-Json);billing=$billing}
    $Window.SetSnapshot(($value | ConvertTo-Json -Depth 12 -Compress))
}
function Show-Gui([switch]$WidgetOnly) {
    Add-Type -AssemblyName System.Windows.Forms;Add-Type -AssemblyName PresentationFramework
    $window=New-Object EvgeniumDesktop
    $closeEvent=New-Object Threading.EventWaitHandle($false,[Threading.EventResetMode]::AutoReset,'Local\EvgeniumNetwork.Close')
    $openEvent=New-Object Threading.EventWaitHandle($false,[Threading.EventResetMode]::AutoReset,'Local\EvgeniumNetwork.Open')
    $billingState=@{Job=$null;LastAttempt=[long]0}
    $billingWorkerScript=@'
param([string]$ApiBase,[string]$Token,[string]$Device)
$ErrorActionPreference='Stop'
Set-StrictMode -Version 2
$script:Api=$ApiBase
function Get-EvgProp($Object,[string]$Name,$Default=$null){
    if($null -eq $Object){return $Default}
    if($Object -is [Collections.IDictionary]){if($Object.Contains($Name)){return $Object[$Name]};return $Default}
    if($Object.PSObject -and $Object.PSObject.Properties[$Name]){return $Object.$Name}
    return $Default
}
function Read-HttpErrorDetail($Exception){
    $detail=@{status=0;error='';message='';billing=$null;raw=''}
    $errorInfo=$Exception
    while($errorInfo -and $errorInfo -isnot [Net.WebException]){$errorInfo=$errorInfo.InnerException}
    if($errorInfo -and $errorInfo.Response){
        $response=$errorInfo.Response
        try{
            if($response -is [Net.HttpWebResponse]){$detail.status=[int]$response.StatusCode}
            try{
                $stream=$response.GetResponseStream()
                if($null -ne $stream){
                    $reader=New-Object IO.StreamReader($stream,[Text.Encoding]::UTF8,$true)
                    try{$detail.raw=$reader.ReadToEnd()}finally{$reader.Dispose()}
                }
            }catch{}
            if($detail.raw){
                try{
                    $parsed=$detail.raw | ConvertFrom-Json
                    if($parsed){
                        foreach($key in @('error','code','reason')){
                            $val=[string](Get-EvgProp $parsed $key '')
                            if($val){$detail.error=$val;break}
                        }
                        $detail.message=[string](Get-EvgProp $parsed 'message' '')
                        $detail.billing=Get-EvgProp $parsed 'billing' $null
                    }
                }catch{}
            }
        }finally{$response.Dispose()}
    }
    return $detail
}
function Invoke-EvgApiJson($Session,[string]$Path,[int]$Seconds,[string]$Csrf='',[byte[]]$Body=$null){
    $proxy=if($Session.Proxy){$null}else{[Net.WebRequest]::GetSystemWebProxy()}
    $method=if($null -ne $Body){'POST'}else{'GET'}
    $reply=[EvgeniumHttp]::RequestJson(($script:Api+$Path),$method,$Csrf,$Body,$Session.Cookies,$proxy,($Seconds*1000),$null)
    if($reply.StatusCode -ne 200){throw 'Сервер отклонил запрос.'}
    return ($reply.Body | ConvertFrom-Json)
}
function Get-EvgSessionCsrf($Session){
    try{$reply=Invoke-EvgApiJson $Session '/api/session' 6}
    catch{
        $errorInfo=$_.Exception
        while($errorInfo -and $errorInfo -isnot [Net.WebException]){$errorInfo=$errorInfo.InnerException}
        if(!$errorInfo -or $errorInfo.Status -eq [Net.WebExceptionStatus]::ProtocolError){throw}
        $Session.Proxy=[Net.WebProxy]::new()
        $reply=Invoke-EvgApiJson $Session '/api/session' 12
    }
    if($reply.csrf -notmatch '^[A-Za-z0-9_-]{20,128}$'){throw 'Сервер не подтвердил сессию.'}
    return $reply.csrf
}
function Request-BillingStatus([string]$Tok,[string]$Dev,[string]$Base){
    if(!$Tok -or !$Dev){return $null}
    if($Base){$script:Api=$Base}
    $session=[pscustomobject]@{Proxy=$null;Cookies=(New-Object Net.CookieContainer)}
    $csrf=Get-EvgSessionCsrf $session
    $bodyJson=(@{token=$Tok;device=$Dev} | ConvertTo-Json -Compress)
    $reply=Invoke-EvgApiJson $session '/api/billing' 10 $csrf ([Text.Encoding]::UTF8.GetBytes($bodyJson))
    if(!$reply -or !(Get-EvgProp $reply 'ok' $false)){throw 'Сервер отклонил запрос статуса тарифа.'}
    $billing=Get-EvgProp $reply 'billing' $null
    if($null -eq $billing){throw 'Сервер не вернул данные тарифа.'}
    return $billing
}
try{
    $billing=Request-BillingStatus $Token $Device $ApiBase
    @{ok=$true;device=$Device;billing=$billing;status=200;error='';message=''}
}catch{
    $detail=Read-HttpErrorDetail $_.Exception
    $msg=$_.Exception.Message
    if($detail.status -eq 401){$msg='Токен недействителен или доступ отозван. Проверьте токен.'}
    elseif($detail.status -eq 429){$msg='Слишком много попыток. Подождите несколько минут.'}
    elseif($detail.status -eq 403){
        $errCode=([string]$detail.error).ToLowerInvariant()
        if($errCode -in @('billing_disabled','disabled_by_admin','access_disabled')){$msg='Доступ к VPN отключён администратором.'}
        elseif($errCode -in @('tariff_expired','suspended_calendar','suspended_unpaid','billing_suspended')){$msg='Срок действия тарифа истёк. Доступ к VPN приостановлен.'}
        elseif($errCode -eq 'request_rejected'){$msg='Сервер отклонил запрос сессии. Повторите попытку.'}
        else{$msg='Доступ к VPN ограничен сервером. Проверьте статус тарифа.'}
    }
    @{ok=$false;device=$Device;billing=$detail.billing;status=$detail.status;error=$detail.error;message=$msg}
}finally{
    $Token=$null
}
'@
    $billingPollTimer=New-Object Windows.Threading.DispatcherTimer;$billingPollTimer.Interval=[TimeSpan]::FromMilliseconds(150)
    $billingPollTimer.add_Tick({
        $job=$billingState.Job
        if($null -eq $job -or !$job.Handle.IsCompleted){return}
        $billingPollTimer.Stop()
        $billingState.Job=$null
        $res=$null
        $errText=$null
        try{$res=$job.Ps.EndInvoke($job.Handle)}
        catch{$errText=$_.Exception.Message}
        finally{
            try{$job.Ps.Dispose()}catch{}
            try{$job.Runspace.Dispose()}catch{}
        }
        if($window.IsDisposed){return}
        $currentState=Read-State
        if($res -and $res.Count -gt 0){
            $item=$res[0]
            if($item -and $item.ok -and $item.billing -and $currentState.device -ceq $item.device){
                Save-BillingCache $item.device $item.billing
                try{Snapshot-Desktop $window}catch{$window.SetError($_.Exception.Message)}
            }elseif($item -and !$item.ok){
                if($item.billing -and $currentState.device -ceq $item.device){
                    Save-BillingCache $item.device $item.billing
                    try{Snapshot-Desktop $window}catch{}
                }
                if($job.Manual -or $item.status -eq 401){
                    $msg=if($item.message){[string]$item.message}else{'Не удалось обновить статус тарифа.'}
                    $window.SetError($msg)
                }
            }
        }elseif($job.Manual -and $errText){
            $window.SetError($errText)
        }
    }.GetNewClosure())
    $apiUrl=[string]$script:Api
    $startBillingRefresh={
        param([bool]$Force=$false,[bool]$Manual=$false)
        $tokenPlain=$null
        $rs=$null
        $ps=$null
        try{
            if($null -ne $billingState.Job){return}
            $state=Read-State
            if(!$state.token -or !$state.device){Clear-BillingCache;return}
            $now=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            if(!$Force){
                if(($now-$billingState.LastAttempt) -lt 60){return}
                if((Get-BillingCacheAge $state) -lt 60){return}
            }
            $billingState.LastAttempt=$now
            $tokenPlain=Unseal $state.token
            $deviceId=[string]$state.device
            $rs=[RunspaceFactory]::CreateRunspace()
            $rs.ApartmentState=[Threading.ApartmentState]::MTA
            $rs.Open()
            $ps=[PowerShell]::Create()
            $ps.Runspace=$rs
            $null=$ps.AddScript($billingWorkerScript).AddArgument($apiUrl).AddArgument($tokenPlain).AddArgument($deviceId)
            $handle=$ps.BeginInvoke()
            $billingState.Job=@{Ps=$ps;Runspace=$rs;Handle=$handle;Manual=$Manual;Device=$deviceId}
            $billingPollTimer.Start()
        }catch{
            if($null -ne $ps){try{$ps.Dispose()}catch{}}
            if($null -ne $rs){try{$rs.Dispose()}catch{}}
            if($Manual -and !$window.IsDisposed){$window.SetError($_.Exception.Message)}
        }finally{
            $tokenPlain=$null
        }
    }.GetNewClosure()
    $handler={param($action,$raw)
        $request=$raw | ConvertFrom-Json
        if ($action -in @('refresh','running','token-edit','billing-refresh')) {
            try {
                switch($action){
                    'refresh'{Snapshot-Desktop $window}
                    'running'{$window.SetApps((ConvertTo-Json -InputObject @(Get-RunningApps) -Compress))}
                    'token-edit'{$saved=Read-State;$window.SetTokenEditing($(if($saved.token){Unseal $saved.token}else{''}))}
                    'billing-refresh'{
                        $saved=Read-State
                        if(!$saved.token){throw 'Сначала подтвердите токен клиента.'}
                        & $startBillingRefresh $true $true
                    }
                }
            }catch{$window.SetError($_.Exception.Message)}
            return
        }
        $window.SetBusy($true);[EvgeniumDesktop]::PumpEvents()
        try {
            switch ($action) {
                'toggle' {$window.LastRecovery='';if ((Tunnel-Running) -or (Read-EngineStatus).protected) {$null=Disconnect-Vpn}else{$window.LastRecovery=[string](Connect-Vpn)}}
                'repair' {$window.LastRecovery='';$window.LastRecovery=[string](Connect-Vpn -Repair)}
                'public-open' {$state=Read-State;if(!$state.token){throw 'Сначала подтвердите токен во вкладке VPN.'};$window.PublicPort.Open((Unseal $state.token),$state.device,$request.port,$request.protocol)}
                'live-support' {
                    $saved=Read-State
                    if(!$saved.token){throw 'Сначала подтвердите токен VPN.'}
                    $scriptFile=Join-Path $ExecutableDirectory 'live_support.py'
                    $python=Join-Path $ExecutableDirectory 'port-runtime\python.exe'
                    Start-Process -FilePath $python -ArgumentList ('-I "'+$scriptFile+'"')
                }
                'public-close' {$window.PublicPort.Dispose()}
                'token-save' {$window.PublicPort.Dispose();Set-Token $request.token ''; $window.SavedToken()}
                'rename' {Rename-Device $request.name; $window.SavedName()}
                {$_ -in @('add','remove','base','route','bluestacks-russia')} {Change-Policy $action $request}
                'option' {Set-Option $request.name ([bool]$request.value)}
                'update' {
                    $channel=if($request.PSObject.Properties['channel'] -and $request.channel){[string]$request.channel}else{'stable'}
                    $message=Update-App -Channel $channel -Window $window
                    if($global:EvgeniumInstallerStarted){$window.ExitApplication();return}
                    [Windows.Forms.MessageBox]::Show(($message -join "`n"),'EvgeniumVPN')
                }
                'zapret' {
                    $window.FinishReportProgress('Ищу компоненты Flowseal на локальных дисках…')
                    [EvgeniumDesktop]::PumpEvents()
                    $window.FinishReportProgress((Invoke-ZapretCleanup))
                }
                'diagnostic' {
                    if(!(Read-State).token){throw 'Подтвердите токен перед отправкой отчёта.'}
                    $answer=[Windows.Forms.MessageBox]::Show('Проверю папки, права, ошибки Photoshop и Telegram, сеть и VPN. В локальных папках создам и удалю только небольшие тестовые файлы. В отчёт уйдут технические результаты и счётчики. Имена файлов, пути, содержимое, токен и ключи туда не попадут. Обычно это занимает несколько минут. Начать?','Полный анализ для разработчика',[Windows.Forms.MessageBoxButtons]::YesNo,[Windows.Forms.MessageBoxIcon]::Information)
                    if($answer -ne [Windows.Forms.DialogResult]::Yes){return}
                    $null=Invoke-DesktopReport $window
                }
            }
            Snapshot-Desktop $window
            if($action -in @('token-save','rename','toggle')){$billingState.LastAttempt=[long]0;& $startBillingRefresh $true $false}
            if($action -in @('add','remove','base')){$window.RefreshPolicy()}
        } catch {
            if($action -in @('diagnostic','zapret')){$window.FinishReportProgress($_.Exception.Message)}
            $window.SetError($_.Exception.Message)
        }
        finally {if(!$window.IsDisposed){$window.SetBusy($false)}}
    }.GetNewClosure()
    $window.add_Operation($handler)
    $timer=New-Object Windows.Threading.DispatcherTimer;$timer.Interval=[TimeSpan]::FromSeconds(2)
    $timer.add_Tick({
        if($closeEvent.WaitOne(0)){$window.ExitApplication();return}
        if($openEvent.WaitOne(0)){$window.OpenMain();& $startBillingRefresh $false $false}
        if(!$window.Busy){
            try{Snapshot-Desktop $window}catch{$window.SetError($_.Exception.Message)}
            if($window.Visible){& $startBillingRefresh $false $false}
        }
    }.GetNewClosure())
    # The retired floating widget is intentionally not recreated on upgrade.
    if($WidgetOnly){$window.StartInTray()}
    if(!(Get-Service -Name $script:EngineService -ErrorAction SilentlyContinue)){Restore-EvgProxy}
    $application=New-Object Windows.Application;$application.ShutdownMode='OnMainWindowClose'
    try {
        $script:GuiPumpActive=$true
        Snapshot-Desktop $window
        $window.SetApps((ConvertTo-Json -InputObject @(Get-RunningApps) -Compress))
        $timer.Start();& $startBillingRefresh $false $false;$null=$application.Run($window)
    }finally{
        $script:GuiPumpActive=$false
        $timer.Stop()
        $billingPollTimer.Stop()
        if($null -ne $billingState.Job){
            try{$billingState.Job.Ps.Stop()}catch{}
            try{$billingState.Job.Ps.Dispose()}catch{}
            try{$billingState.Job.Runspace.Dispose()}catch{}
            $billingState.Job=$null
        }
        $closeEvent.Dispose();$openEvent.Dispose();$window.Dispose()
    }
}
function Test-Desktop {
    Add-Type -AssemblyName PresentationFramework
    $window=New-Object EvgeniumDesktop
    try {
        $sample=@{has_token=$true;device_name='Устройство-1';running=$false;engine=@{state='disconnected';message='VPN отключён.';protected=$false;ranking=@()};policy=@{applications=@('C:\Program Files\Очень длинное название приложения\application.exe');networks=@('subdomain.long-example.com');ports=@('tcp:30000-40000:out');dns=@('192.168.0.1');disabled_base=@();route='auto'};options=@{widget=$true;startup=$false};routes=@(@{id='long-route';label='Очень длинное название маршрута — HSVDS → Эстония — резервный транспорт'})}
        $window.SetSnapshot(($sample | ConvertTo-Json -Depth 8 -Compress));$window.Show();[EvgeniumDesktop]::PumpEvents()
        if($window.WindowStyle -ne 'None' -or $window.ResizeMode -ne 'CanResize'){throw 'Custom chrome or resizing unavailable'}
        if(!$window.FindVisual('windowTitleBar') -or !$window.FindVisual('minimizeWindow') -or !$window.FindVisual('closeWindow')){throw 'Accessible caption controls missing'}
        $window.ValidateChrome()
        $out=if($env:RUNNER_TEMP){Join-Path $env:RUNNER_TEMP 'evgenium-windows'}else{$env:TEMP}
        foreach($size in @(@(860,580),@(1040,740),@(1500,900),@(920,660))) {
            $window.Width=$size[0];$window.Height=$size[1]
            foreach($page in 0..5){$window.Navigate($page);$window.ValidateLayout(1);$window.SavePreview((Join-Path $out ('ui-'+$size[0]+'-page-'+$page+'.png')))}
        }
        # Repeated grow/shrink catches stale pixels and invalid layout on the next frame.
        foreach($i in 1..30){$window.Width=860+($i%7)*80;$window.Height=580+($i%5)*50;[EvgeniumDesktop]::PumpEvents();$window.ValidateLayout(1)}
        $window.Width=1040;$window.Height=740;$window.Navigate(0)
        $window.SetTokenEditing('EVN1-'+('a'*43));$window.ValidateLayout(1);$window.SavedToken()
        $sample.has_token=$false;$sample.engine.message=('Длинное сообщение о состоянии сети. '*12);$window.SetSnapshot(($sample | ConvertTo-Json -Depth 8 -Compress));$window.ValidateLayout(1)
        $sample.has_token=$true;$sample.engine.message='VPN отключён.';$window.SetSnapshot(($sample | ConvertTo-Json -Depth 8 -Compress))
        $daysGrace=@(1..31 | ForEach-Object {@{date=('2026-12-{0:00}' -f $_);state=$(if($_ -le 8){'paid'}else{'grace'})}})
        $daysDisabled=@(1..31 | ForEach-Object {@{date=('2026-12-{0:00}' -f $_);state=$(if($_ -le 20){'paid'}else{'off'})}})
        $daysInfinite=@(1..31 | ForEach-Object {@{date=('2026-12-{0:00}' -f $_);state='infinite'}})
        $billingSnapshots=@(
            @{schema=1;timezone='Europe/Moscow';today='2026-12-09';tariff='standard';tariff_label='Стандартный';access_enabled=$true;vpn_allowed=$true;status='grace_unpaid';in_grace=$true;unpaid_notice=$true;unpaid_text='Текущий месяц не оплачен';remaining_days=0;paid_until='2026-12-08';grace_until='2027-01-08';next_payment_date='2026-12-09';calendar=@{year=2026;month=12;days=$daysGrace}},
            @{schema=1;timezone='Europe/Moscow';today='2026-12-09';tariff='custom';tariff_label='Нестандартный';access_enabled=$false;vpn_allowed=$false;status='disabled_by_admin';in_grace=$false;unpaid_notice=$false;unpaid_text='';remaining_days=12;paid_until='2026-12-20';grace_until=$null;next_payment_date=$null;calendar=@{year=2026;month=12;days=$daysDisabled}},
            @{schema=1;timezone='Europe/Moscow';today='2026-12-09';tariff='infinite';tariff_label='Бесконечный';access_enabled=$true;vpn_allowed=$true;status='active_infinite';in_grace=$false;unpaid_notice=$false;unpaid_text='';remaining_days=$null;paid_until=$null;grace_until=$null;next_payment_date=$null;calendar=@{year=2026;month=12;days=$daysInfinite}}
        )
        foreach($b in $billingSnapshots){
            $sample['billing']=$b
            $window.SetSnapshot(($sample | ConvertTo-Json -Depth 12 -Compress))
            foreach($size in @(@(860,580),@(1040,740))){$window.Width=$size[0];$window.Height=$size[1];$window.Navigate(0);$window.ValidateLayout(1)}
        }
        $sample.Remove('billing')
        $window.SetSnapshot(($sample | ConvertTo-Json -Depth 12 -Compress))
        foreach($size in @(@(860,580),@(1040,740))){$window.Width=$size[0];$window.Height=$size[1];$window.Navigate(0);$window.ValidateLayout(1)}
        $window.Width=1040;$window.Height=740
        $window.SetBusy($true);$window.SetBusy($false);$window.WindowState='Minimized';[EvgeniumDesktop]::PumpEvents();if($window.WindowState -ne 'Minimized'){throw 'Minimize failed'}
        $window.OpenMain();$window.Close();if($window.Visible -or $window.IsDisposed){throw 'Close must hide to tray'};$window.OpenMain();[EvgeniumDesktop]::PumpEvents()
        $window.SavedToken();$window.SetSnapshot(($sample | ConvertTo-Json -Depth 8 -Compress))
        foreach($dpi in @(96,120,144,192)){$window.SavePreviewAtDpi((Join-Path $out ('ui-dpi-'+$dpi+'.png')),$dpi)}
        $window.SavePreview((Join-Path $env:RUNNER_TEMP 'evgenium-windows-ui.png'))
        # Native compositor screenshot, in addition to an offscreen render.
        Add-Type -AssemblyName System.Drawing
        $bounds=$window.RestoreBounds;$bmp=New-Object Drawing.Bitmap([int]$window.ActualWidth,[int]$window.ActualHeight);$g=[Drawing.Graphics]::FromImage($bmp)
        try{$g.CopyFromScreen([int]$window.Left,[int]$window.Top,0,0,$bmp.Size);$bmp.Save((Join-Path $out 'ui-native-compositor.png'))}finally{$g.Dispose();$bmp.Dispose()}
        [IO.File]::WriteAllText((Join-Path $out 'ui-selftest.log'),'PASS: 5 pages, 4 sizes, 30 resize cycles, long errors/paths, token edit, native compositor, minimize/tray. Real multi-monitor DPI still needs physical Windows verification.')
    }catch{
        if($env:RUNNER_TEMP){[IO.File]::WriteAllText((Join-Path $env:RUNNER_TEMP 'evgenium-windows/ui-selftest.log'),($_.Exception.ToString()+"`n"+$_.ScriptStackTrace),[Text.Encoding]::UTF8)}
        throw
    }finally{$window.AllowExit=$true;$window.Close();$window.Dispose()}
}
