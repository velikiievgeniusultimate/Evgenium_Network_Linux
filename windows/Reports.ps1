function Set-EvgAnalysisStep($Window,[string]$Label,[int]$Step,[int]$Total,[int]$Seconds) {
    if($null -ne $Window){
        $Window.SetReportProgress($Label,$Step,$Total,$Seconds)
        [EvgeniumDesktop]::PumpEvents()
    }
}
function Get-EvgTcpStatistics {
    try { return [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetTcpIPv4Statistics() } catch { return $null }
}
function Create-Report([switch]$Full,$Window) {
    $extras=$null;$network='ok'
    $checks=@{routes=@();transfers=@();packets=@{};services=@()}
    $before=Get-EvgTcpStatistics
    $exe=Join-Path $ExecutableDirectory 'EvgeniumEngine.exe'
    $gui=Join-Path $ExecutableDirectory 'Evgenium.exe'
    $pump=$null
    if($Window){$pump=[Action]{[EvgeniumDesktop]::PumpEvents()}}
    if($Full) {
        $plan=@(Get-EvgSupportPlan);$step=0;$total=$plan.Count+4
        $budget=325
        foreach($task in $plan){$budget+=$task.seconds}
        $extras=@{}
        foreach($task in $plan){
            $step++
            Set-EvgAnalysisStep $Window $task.label $step $total $budget
            $watch=[Diagnostics.Stopwatch]::StartNew()
            try {
                $part=[EvgeniumProcess]::Run($gui,('--command support-check-'+$task.id),'',($task.seconds*1000),$pump)
                if($part.ExitCode -ne 0){throw 'probe failed'}
                $extras[$task.id]=$part.Output | ConvertFrom-Json
            } catch {
                $kind=if($_.Exception.GetBaseException() -is [TimeoutException]){'timeout'}else{'error'}
                $extras[$task.id]=@{status=$kind;elapsed_ms=[Math]::Min(120000,[int]$watch.ElapsedMilliseconds)}
            }
            $budget-=$task.seconds
        }
        Set-EvgAnalysisStep $Window 'Подготовка VPN для сетевого теста' ($step+1) $total 325
    }
    try {
        if (!(Tunnel-Running)) {$null=Connect-Vpn}
    } catch {
        if(!$Full){throw}
        $network='connect_failed'
    }
    if($Full){
        Set-EvgAnalysisStep $Window 'Discord: приложение, DNS, API, CDN и WebSocket' ($step+2) $total 265
        $watch=[Diagnostics.Stopwatch]::StartNew()
        try {
            $part=[EvgeniumProcess]::Run($gui,'--command support-check-discord','',40000,$pump)
            if($part.ExitCode -ne 0){throw 'Discord probe failed'}
            $extras.discord=$part.Output | ConvertFrom-Json
        } catch {
            $kind=if($_.Exception.GetBaseException() -is [TimeoutException]){'timeout'}else{'error'}
            $extras.discord=@{status=$kind;elapsed_ms=[int]$watch.ElapsedMilliseconds}
        }
        Set-EvgAnalysisStep $Window 'Маршруты, отправка, UDP, DNS и доступность сервисов' ($step+3) $total 225
    }
    if($network -eq 'ok'){
        try {
            $result=[EvgeniumProcess]::Run($exe,('diagnose '+$script:Sid),'',180000,$pump)
            if ($result.ExitCode -ne 0) {throw 'Диагностика сети не завершилась.'}
            $checks=$result.Output | ConvertFrom-Json
            $outcome=$checks.engine.outcome
            if($outcome -eq 'no_verified_exit'){$network='connect_failed'}
            elseif($outcome -eq 'busy'){$network='timeout'}
            elseif($outcome -ne 'ok'){$network='error'}
        } catch {
            if(!$Full){throw}
            $network=if($_.Exception.GetBaseException() -is [TimeoutException]){'timeout'}else{'error'}
        }
    }
    $after=Get-EvgTcpStatistics
    $counters=@{}
    if($null -ne $before -and $null -ne $after){
        $counters=@{tcp_sent=[Math]::Max(0,$after.SegmentsSent-$before.SegmentsSent);tcp_received=[Math]::Max(0,$after.SegmentsReceived-$before.SegmentsReceived);tcp_retransmitted=[Math]::Max(0,$after.SegmentsResent-$before.SegmentsResent)}
    }
    $adapter=@(Get-NetAdapterStatistics -ErrorAction SilentlyContinue | Select-Object -First 64 | ForEach-Object {
        @{received_bytes=[long]$_.ReceivedBytes;sent_bytes=[long]$_.SentBytes;received_errors=[long]$_.ReceivedPacketErrors;sent_errors=[long]$_.OutboundPacketErrors;received_discards=[long]$_.ReceivedDiscardedPackets;sent_discards=[long]$_.OutboundDiscardedPackets}
    })
    $report=@{schema=1;event='support_bundle';system='windows';manager=$script:Version;report_id=([Guid]::NewGuid().ToString('N'));time=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds();os_build=[Environment]::OSVersion.Version.Build;checks=$checks;counters=$counters;adapters=$adapter}
    if($Full){$report.schema=2;$report.local=$extras;$report.network_status=$network}
    Protect-Directory $script:Data
    $path=Join-Path $script:Data ('report-'+$report.report_id+'.json')
    Save-PrivateJSON $path $report
    return $report
}
function Send-Report($Report) {
    $state=Read-State
    if (!$state.token -or !$state.private_key) {throw 'Для отправки отчёта подтвердите токен клиента.'}
    $session=New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $csrf=Get-EvgSessionCsrf $session
    $key=Invoke-Engine 'pubkey' (Unseal $state.private_key)
    $body=@{token=(Unseal $state.token);device=$state.device;public_key=$key;report=$Report} | ConvertTo-Json -Depth 15 -Compress
    try {
        $reply=Invoke-EvgApiJson $session '/api/report' 30 $csrf ([Text.Encoding]::UTF8.GetBytes($body))
        if (!$reply.ok -or $reply.report_id -cne $Report.report_id) {throw 'Сервер не подтвердил сохранение отчёта.'}
        return $Report.report_id
    } finally {$body=$null}
}

function Invoke-DesktopReport($Window) {
    $report=Create-Report -Full -Window $Window
    $total=@(Get-EvgSupportPlan).Count+4
    Set-EvgAnalysisStep $Window 'Отправка отчёта разработчику' $total $total 55
    try {
        $app=Join-Path $ExecutableDirectory 'Evgenium.exe'
        $sent=[EvgeniumProcess]::Run($app,('--command support-send --result-id '+$report.report_id),'',55000,[Action]{[EvgeniumDesktop]::PumpEvents()})
        if($sent.ExitCode -ne 0 -or $sent.Output -cne $report.report_id){throw 'Сервер не подтвердил получение.'}
    } catch {
        $Window.LastReport='Сервер не подтвердил отправку. Файл отчёта: '+(Join-Path $script:Data ('report-'+$report.report_id+'.json'))
        throw $Window.LastReport
    }
    $Window.LastReport='Отчёт отправлен: '+$report.report_id
    $discord=$report.local.discord
    $summary='Отчёт доставлен разработчику.'
    if($report.network_status -ne 'ok'){
        $summary+=' Проверка VPN прервалась.'
        if($report.checks.PSObject.Properties['engine']){
            $outcome=$report.checks.engine.outcome
            if($outcome -like 'local_*'){$summary+=' Сетевое ядро на компьютере не ответило.'}
            if($outcome -eq 'no_verified_exit'){$summary+=' Эстонский выход не подтверждён.'}
        }
    }
    if($discord.PSObject.Properties['gateway']){
        $failed=@('dns','api','cdn','gateway' | Where-Object {$discord.$_ -ne 'ok'})
        if($failed.Count){$summary+=' Discord: сбой '+($failed -join ', ')+'.'}else{$summary+=' Discord: DNS, API, CDN и WebSocket доступны.'}
        if($discord.russia_app_rule){$summary+=' Для приложения задан российский маршрут.'}
        elseif($discord.direct_app_rule){$summary+=' Для приложения включён обход VPN.'}
    }else{$summary+=' Проверка Discord не завершилась.'}
    $Window.FinishReportProgress($summary)
    return $report
}
