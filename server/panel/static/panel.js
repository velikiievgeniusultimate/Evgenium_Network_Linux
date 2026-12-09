'use strict';
const $=s=>document.querySelector(s);
let csrf='',snapshot=null,sessionState=null,view='dashboard',importId='',renamePath='',deleteId='',limitTarget=null,billingModalState=null,clearTokenTimer;
let currentWindow=localStorage.getItem('evg_panel_window')||'15m';
let lang=localStorage.getItem('evg_panel_lang')||'ru';
let clientAnalytics=null,serverAnalytics=null,incidentAnalytics=null;

const I18N={
  ru:{
    side_space:'ПРОСТРАНСТВО СЕТИ',nav_users:'Клиенты и лимиты',nav_network:'Серверы и канал',
    nav_stability:'Стабильность',nav_audit:'Журнал доступа',privacy_badge:'Без сбора посещений',
    zero_dest_pill:'⌑ Zero-Destination: 0 доменов/DNS/IP',btn_forget:'Забыть этот браузер',btn_logout:'Выйти',
    auth_eyebrow:'СВЯЗЬ В ВАШЕМ РИТМЕ',auth_h1_top:'Ваша сеть.',auth_h1_bot:'Ваш ритм.',
    auth_intro_desc:'Пользователи, нагрузка серверов, лимиты скорости и связь между HSVDS и Эстонией — строго без сбора посещений.',
    auth_route_devices:'Устройства',auth_route_ee:'Эстония',auth_tag:'ТОЛЬКО ДЛЯ ВЛАДЕЛЬЦА',
    auth_pw_lbl:'Пароль',auth_code_lbl:'Код Google Authenticator',auth_login_btn:'Войти в панель',
    auth_boot_lbl:'Ключ первоначальной настройки',auth_boot_hint:'Ключ доступен владельцу через SSH. Он открывает только настройку первого входа.',
    auth_boot_btn:'Настроить защиту',auth_qr_hint:'В Google Authenticator нажмите «+» → «Сканировать QR-код».',
    auth_new_pw_lbl:'Новый пароль',auth_pw_min:'Не менее 14 символов',auth_app_code_lbl:'Код из приложения',
    auth_setup_btn:'Завершить настройку',auth_footer_note:'Ссылка на панель не даёт доступа к токенам',
    page_login:'Вход',page_setup:'Первый вход',
    auth_title_login:'Вход в панель',auth_title_setup:'Настройте защиту',
    auth_sub_setup:'Привяжите Google Authenticator и создайте пароль владельца.',
    auth_sub_remembered:'Этот браузер запомнен на 30 дней после входа. Введите код Google Authenticator.',
    auth_sub_default:'Введите пароль и код Google Authenticator. Браузер будет запомнен на 30 дней.',
    footer_auth:'HSVDS · панель управления',
    users_eyebrow:'НАГРУЗКА И УПРАВЛЕНИЕ ДОСТУПОМ',users_title:'Клиенты и лимиты скорости',
    users_sub:'Только нагрузка VPN-туннеля (Мбит/с, объём, доля сервера) и управление лимитами. Никаких доменов, URL, DNS или IP назначения.',
    add_user:'＋ Добавить пользователя',kpi_users:'Пользователи',kpi_users_sub:'Единый доступ для каждого',
    kpi_devices:'Устройства',kpi_devices_sub:'Зарегистрировано в сети',kpi_online:'Подключения сейчас',
    kpi_throughput:'Текущая нагрузка VPN',kpi_sla:'Канал и SLA 24ч',list_heading:'Доступ и нагрузка',
    users_footnote:'Токен скрыт по умолчанию. Сбор посещений строго отключён: фиксируются только байты и битрейт туннеля.',
    servers_eyebrow:'ИНФРАСТРУКТУРА HSVDS ↔ ESTONIA',servers_title:'Серверы и межсерверный канал',
    servers_sub:'Нагрузка на оба сервера, скорость канала между ними, RTT, потери FEC и статус всех резервных маршрутов.',
    btn_refresh:'Обновить',chart_link_speed:'Скорость между серверами (Мбит/с)',
    chart_cpu:'Нагрузка CPU серверов (%)',chart_rtt:'Задержка межсерверного канала (мс) и потери',
    stab_eyebrow:'АНАЛИТИКА СТАБИЛЬНОСТИ',stab_title:'Что ломается, когда и как',
    stab_sub:'Хронология обвалов, переключений транспорта, ошибок рукопожатий, рестартов служб и флапов сессий.',
    stab_histogram:'Инциденты во времени',flt_severity:'Критичность',flt_component:'Компонент',flt_node:'Узел',
    audit_eyebrow:'БЕЗОПАСНОСТЬ',audit_title:'Журнал доступа',
    audit_sub:'Входы, операции с токенами и лимитами. Секреты и посещения в журнал не попадают.',
    lim_dl:'Скачивание (↓ Мбит/с)',lim_ul:'Отдача (↑ Мбит/с)',
    page_dashboard:'Клиенты и лимиты',page_network:'Серверы и канал',page_stability:'Стабильность',page_audit:'Журнал доступа',
    online:'Подключено',offline:'Не подключено',unknown:'Статус неизвестен',revoked:'Доступ отозван',
    speed_limit:'Лимит скорости',no_limit:'Без лимита',default_200_short:'200 (по умолч.)',
    default_200_badge:'200 Мбит/с (по умолч.)',uncapped_475_badge:'475 Мбит/с (без инд. лимита)',
    shaper_root_lbl:'Корневой потолок',shaper_def_lbl:'Лимит по умолчанию',shaper_mode_lbl:'Справедливый шейпер',
    shaper_ctrl_lbl:'Приоритет keepalive/DNS/ICMP (1:10)',shaper_clients_lbl:'Клиентов в шейпере',
    load_share:'Доля нагрузки',
    throttled:'Ограничено tc',paths_title:'Матрица резервных маршрутов (resilient-health)',
    no_incidents:'Инцидентов за выбранный период не зафиксировано.',
    legend_loss:'Потери',flt_all:'Все',search_placeholder:'Найти пользователя…',
    acc_suffix:' (акк.)',deleting:'Удаление…',finish_delete:'Завершить удаление',
    revoking:'Отзыв…',finish_revoke:'Завершить отзыв',
    btn_cancel:'Отмена',btn_close:'Закрыть',btn_save:'Сохранить',
    dlg_user_title:'Новый пользователь',
    dlg_user_desc:'Токен создаётся один раз. Этот же токен можно использовать на нескольких устройствах.',
    dlg_user_name_lbl:'Имя пользователя',dlg_user_placeholder:'Например, Александр Иванов',
    dlg_user_submit:'Создать пользователя',dlg_token_title:'Токен пользователя',
    dlg_token_desc:'Передайте этот токен пользователю для всех его устройств.',
    dlg_copy_token:'Скопировать токен',dlg_import_title:'Существующий токен',
    dlg_import_desc:'Ранее сервер сохранял только хеш токена. Вставьте выданный токен: панель проверит его и сохранит зашифрованную копию.',
    dlg_import_lbl:'Токен',dlg_import_submit:'Сохранить токен',
    dlg_rename_title:'Изменить имя',dlg_rename_lbl:'Имя',
    dlg_delete_title:'Удалить пользователя?',
    dlg_delete_pre:'Будет удалён пользователь ',
    dlg_delete_post:'. Его токен перестанет работать, сертификаты будут отозваны, а устройства отключатся от VPN. Отменить удаление нельзя.',
    dlg_delete_submit:'Удалить пользователя',
    dlg_limit_hint:'Ограничение применяется на сетевом уровне сервера (tc HTB + fq_codel, 200 Мбит/с по умолч., корень 475 Мбит/с) и не затрагивает других клиентов.',
    dlg_limit_200:'200 (по умолч.)',dlg_limit_unlim:'∞ Без инд. лимита (475)',dlg_limit_clear:'Сбросить на 200 Мбит/с',dlg_limit_apply:'Применить лимит',
    rename_device_title:'Имя устройства',rename_user_title:'Имя пользователя и токена',
    rename_device_hint:'Это имя будет отображаться в списке подключений.',
    rename_user_hint:'Меняется подпись карточки. Сам токен и подключения останутся прежними.',
    token_word:'токен',no_audit:'Событий пока нет.',
    notice_device_revoked:'Доступ устройства отозван.',
    notice_token_copied:'Токен скопирован в буфер обмена.',
    notice_press_ctrl_c:'Используйте Ctrl+C.',
    notice_user_created:'Пользователь создан.',
    notice_token_saved:'Токен сохранён.',
    notice_name_saved:'Имя сохранено.',
    notice_user_deleted:'Пользователь удалён.',
    notice_limit_applied:'Лимит скорости применён.',
    notice_limit_cleared:'Восстановлен лимит по умолчанию (200 Мбит/с).',
    notice_browser_forgotten:'Браузер забыт.',
    show_pw:'Показать пароль',hide_pw:'Скрыть пароль',
    master_access_on:'Доступ: Вкл',master_access_off:'Доступ: Выкл',
    master_access_lbl:'Ручной доступ (Master Switch)',master_access_hint:'Не зависит от тарифа и календаря',
    tariff_lbl:'Тариф',tariff_infinite:'Бесконечный',tariff_custom:'Нестандартный',tariff_standard:'Стандартный',
    btn_calendar_tariff:'Календарь и тариф',btn_start_standard:'Начать стандартный тариф',btn_mark_paid:'Подтвердить оплату',
    btn_add_day:'+1 день',btn_add_month:'+1 месяц',
    billing_unpaid_banner:'Текущий месяц не оплачен — идёт месяц просрочки (VPN продолжает работать)',
    billing_days_left:'Осталось дней',billing_paid_until:'Оплачено до',billing_grace_until:'Просрочка до',
    billing_next_pay:'Следующая оплата',billing_status_lbl:'Статус доступа',billing_unlimited_days:'Без срока',
    status_active_infinite:'Бесконечный активен',status_active_custom:'Активен по календарю',
    status_active_paid:'Оплачен',status_grace_unpaid:'Текущий месяц не оплачен',
    status_suspended_calendar:'Приостановлен (календарь)',status_suspended_unpaid:'Приостановлен (просрочка)',
    status_disabled_by_admin:'Отключён вручную',
    cal_legend_paid:'Оплачен / рабочий',cal_legend_grace:'Месяц просрочки (в долг)',
    cal_legend_off:'Нерабочий',cal_legend_infinite:'Бесконечный',
    cal_wd_0:'Пн',cal_wd_1:'Вт',cal_wd_2:'Ср',cal_wd_3:'Чт',cal_wd_4:'Пт',cal_wd_5:'Сб',cal_wd_6:'Вс',
    cal_months:'Январь,Февраль,Март,Апрель,Май,Июнь,Июль,Август,Сентябрь,Октябрь,Ноябрь,Декабрь',
    notice_access_enabled:'Доступ включён.',notice_access_disabled:'Доступ отключён.',
    notice_tariff_updated:'Тариф обновлён.',notice_standard_started:'Стандартный тариф запущен.',
    notice_payment_confirmed:'Оплата подтверждена.',notice_calendar_updated:'Календарь обновлён.',
  },
  en:{
    side_space:'NETWORK SPACE',nav_users:'Clients & Limits',nav_network:'Servers & Link',
    nav_stability:'Stability',nav_audit:'Access Audit',privacy_badge:'Zero-Destination Mode',
    zero_dest_pill:'⌑ Zero-Destination: 0 domains/DNS/IPs',btn_forget:'Forget Browser',btn_logout:'Log Out',
    auth_eyebrow:'CONNECT AT YOUR PACE',auth_h1_top:'Your network.',auth_h1_bot:'Your rhythm.',
    auth_intro_desc:'Users, server load, speed limits, and the HSVDS ↔ Estonia link — strictly with zero browsing telemetry.',
    auth_route_devices:'Devices',auth_route_ee:'Estonia',auth_tag:'OWNER ONLY',
    auth_pw_lbl:'Password',auth_code_lbl:'Google Authenticator Code',auth_login_btn:'Sign In',
    auth_boot_lbl:'Initial Setup Key',auth_boot_hint:'Available to the owner via SSH. Unlocks first-time setup only.',
    auth_boot_btn:'Configure Protection',auth_qr_hint:'In Google Authenticator tap "+" → "Scan QR code".',
    auth_new_pw_lbl:'New Password',auth_pw_min:'At least 14 characters',auth_app_code_lbl:'Authenticator Code',
    auth_setup_btn:'Complete Setup',auth_footer_note:'Panel URL does not expose client tokens',
    page_login:'Sign In',page_setup:'Initial Setup',
    auth_title_login:'Panel Sign In',auth_title_setup:'Configure Protection',
    auth_sub_setup:'Link Google Authenticator and set the owner password.',
    auth_sub_remembered:'This browser is remembered for 30 days. Enter your Google Authenticator code.',
    auth_sub_default:'Enter your password and Google Authenticator code. This browser will be remembered for 30 days.',
    footer_auth:'HSVDS · control panel',
    users_eyebrow:'SERVER LOAD & ACCESS CONTROL',users_title:'Clients & Speed Limits',
    users_sub:'VPN tunnel load only (Mbps, volume, server share) and bandwidth limits. Zero domains, URLs, DNS queries, or destination IPs.',
    add_user:'＋ Add User',kpi_users:'Users',kpi_users_sub:'Single token per person',
    kpi_devices:'Devices',kpi_devices_sub:'Registered devices',kpi_online:'Active Sessions',
    kpi_throughput:'Live VPN Load',kpi_sla:'Link & 24h SLA',list_heading:'Access & Load',
    users_footnote:'Token is hidden by default. Browsing telemetry is strictly disabled: only tunnel bytes and bitrate are recorded.',
    servers_eyebrow:'HSVDS ↔ ESTONIA INFRASTRUCTURE',servers_title:'Servers & Interserver Link',
    servers_sub:'Resource load on both nodes, live interserver throughput, RTT, FEC recovery, and backup path matrix.',
    btn_refresh:'Refresh',chart_link_speed:'Interserver Speed (Mbps)',
    chart_cpu:'Server CPU Load (%)',chart_rtt:'Interserver RTT (ms) & Losses',
    stab_eyebrow:'STABILITY ANALYTICS',stab_title:'What Breaks, When & How',
    stab_sub:'Timeline of outages, transport failovers, handshake errors, service restarts, and session flaps.',
    stab_histogram:'Incidents Over Time',flt_severity:'Severity',flt_component:'Component',flt_node:'Node',
    audit_eyebrow:'SECURITY',audit_title:'Access Audit',
    audit_sub:'Logins, token actions, and speed limit updates. Secrets and destinations are never logged.',
    lim_dl:'Download (↓ Mbps)',lim_ul:'Upload (↑ Mbps)',
    page_dashboard:'Clients & Limits',page_network:'Servers & Link',page_stability:'Stability',page_audit:'Access Audit',
    online:'Connected',offline:'Offline',unknown:'Unknown',revoked:'Revoked',
    speed_limit:'Speed Limit',no_limit:'Unlimited',default_200_short:'200 (default)',
    default_200_badge:'200 Mbps (default)',uncapped_475_badge:'475 Mbps (uncapped)',
    shaper_root_lbl:'Root Cap',shaper_def_lbl:'Default Client Cap',shaper_mode_lbl:'Fair Sharing',
    shaper_ctrl_lbl:'Keepalive/DNS/ICMP Priority (1:10)',shaper_clients_lbl:'Active Shaped Clients',
    load_share:'Server share',
    throttled:'tc throttled',paths_title:'Backup Path Matrix (resilient-health)',
    no_incidents:'No incidents recorded in the selected window.',
    legend_loss:'Loss',flt_all:'All',search_placeholder:'Find user…',
    acc_suffix:' (acct.)',deleting:'Deleting…',finish_delete:'Finish delete',
    revoking:'Revoking…',finish_revoke:'Finish revoke',
    btn_cancel:'Cancel',btn_close:'Close',btn_save:'Save',
    dlg_user_title:'New User',
    dlg_user_desc:'Token is generated once. The same token can be used across multiple devices.',
    dlg_user_name_lbl:'User name',dlg_user_placeholder:'e.g. Alex Ivanov',
    dlg_user_submit:'Create User',dlg_token_title:'User Token',
    dlg_token_desc:'Share this token with the user for all of their devices.',
    dlg_copy_token:'Copy Token',dlg_import_title:'Existing Token',
    dlg_import_desc:'Previously only a token hash was stored. Paste the issued token to verify and save an encrypted copy.',
    dlg_import_lbl:'Token',dlg_import_submit:'Save Token',
    dlg_rename_title:'Rename',dlg_rename_lbl:'Name',
    dlg_delete_title:'Delete user?',
    dlg_delete_pre:'User ',
    dlg_delete_post:' will be deleted. Their token will stop working, certificates will be revoked, and devices disconnected. This cannot be undone.',
    dlg_delete_submit:'Delete User',
    dlg_limit_hint:'Shaping is enforced at kernel level (tc HTB + fq_codel, 200 Mbps default, 475 Mbps root cap) without affecting other clients.',
    dlg_limit_200:'200 (default)',dlg_limit_unlim:'∞ Uncapped (Root 475 Mbps)',dlg_limit_clear:'Reset to 200 Mbps (default)',dlg_limit_apply:'Apply Limit',
    rename_device_title:'Device Name',rename_user_title:'User & Token Name',
    rename_device_hint:'This name is shown in the active connections list.',
    rename_user_hint:'Updates only the card label. The token and active connections remain unchanged.',
    token_word:'token',no_audit:'No audit events yet.',
    notice_device_revoked:'Device access revoked.',
    notice_token_copied:'Token copied to clipboard.',
    notice_press_ctrl_c:'Press Ctrl+C to copy.',
    notice_user_created:'User created.',
    notice_token_saved:'Token saved.',
    notice_name_saved:'Name saved.',
    notice_user_deleted:'User deleted.',
    notice_limit_applied:'Speed limit applied.',
    notice_limit_cleared:'Reset to default limit (200 Mbps).',
    notice_browser_forgotten:'Browser forgotten.',
    show_pw:'Show password',hide_pw:'Hide password',
    master_access_on:'Access: On',master_access_off:'Access: Off',
    master_access_lbl:'Manual Access (Master Switch)',master_access_hint:'Independent of tariff and calendar',
    tariff_lbl:'Tariff',tariff_infinite:'Infinite',tariff_custom:'Custom',tariff_standard:'Standard',
    btn_calendar_tariff:'Calendar & Tariff',btn_start_standard:'Start Standard Tariff',btn_mark_paid:'Confirm Payment',
    btn_add_day:'+1 day',btn_add_month:'+1 month',
    billing_unpaid_banner:'Current month is unpaid — grace month active (VPN continues working)',
    billing_days_left:'Days left',billing_paid_until:'Paid until',billing_grace_until:'Grace until',
    billing_next_pay:'Next payment',billing_status_lbl:'Access status',billing_unlimited_days:'Unlimited',
    status_active_infinite:'Infinite active',status_active_custom:'Active (calendar)',
    status_active_paid:'Paid',status_grace_unpaid:'Current month unpaid',
    status_suspended_calendar:'Suspended (calendar)',status_suspended_unpaid:'Suspended (overdue)',
    status_disabled_by_admin:'Disabled by admin',
    cal_legend_paid:'Paid / working',cal_legend_grace:'Grace / debt month',
    cal_legend_off:'Off',cal_legend_infinite:'Infinite',
    cal_wd_0:'Mo',cal_wd_1:'Tu',cal_wd_2:'We',cal_wd_3:'Th',cal_wd_4:'Fr',cal_wd_5:'Sa',cal_wd_6:'Su',
    cal_months:'January,February,March,April,May,June,July,August,September,October,November,December',
    notice_access_enabled:'Access enabled.',notice_access_disabled:'Access disabled.',
    notice_tariff_updated:'Tariff updated.',notice_standard_started:'Standard tariff started.',
    notice_payment_confirmed:'Payment confirmed.',notice_calendar_updated:'Calendar updated.',
  },
};
const t=k=>(I18N[lang]||I18N.ru)[k]||k;

const ERROR_I18N={
  ru:{
    confirmation_required:'Подтвердите отзыв устройства.',
    revoke_incomplete:'Отзыв устройства не завершён. Доступ запрещён в базе; повторите отзыв для отключения активного соединения.',
    invalid_credentials:'Неверный пароль или код. Уже использованный код повторно не принимается.',
    invalid_code:'Проверьте код Google Authenticator и время на телефоне.',
    password_length:'Пароль должен содержать от 14 до 256 символов.',
    too_many_attempts:'Слишком много попыток. Повторите вход через 15 минут.',
    request_rejected:'Запрос отклонён. Обновите страницу и проверьте ключ настройки.',
    person_exists:'Пользователь с таким именем уже существует.',
    token_mismatch:'Токен не принадлежит этому пользователю.',
    legacy_token_unavailable:'Текст старого токена не сохранён.',
    broker_unavailable:'Служба выдачи временно недоступна.',
    delete_incomplete:'Удаление не завершено.',
    invalid_name:'Имя должно содержать от 1 до 80 символов.',
    invalid_device_name:'Имя устройства должно содержать от 1 до 64 символов.',
    device_missing:'Устройство не найдено у этого пользователя.',
    account_missing:'Пользователь удалён или ожидает завершения удаления.',
    token_changed_outside_panel:'Токен изменён вне панели.',
    invalid_speed_limit:'Допустимый лимит скорости: от 0.5 до 1000 Мбит/с.',
    login_required:'Сессия завершена. Войдите снова.',
    invalid_date:'Некорректная дата календаря.',
    invalid_tariff:'Неизвестный тариф.',
    invalid_days:'Укажите от 1 до 366 дней.',
    invalid_month:'Некорректный месяц.',
    billing_not_standard:'Подтверждение оплаты доступно только на стандартном тарифе.',
    reconcile_failed:'Не удалось применить блокировку доступа на VPN-сервере.',
  },
  en:{
    confirmation_required:'Please confirm device revocation.',
    revoke_incomplete:'Device revocation incomplete. Access is blocked in DB; retry to disconnect active session.',
    invalid_credentials:'Invalid password or TOTP code. A used code cannot be reused.',
    invalid_code:'Check your Google Authenticator code and phone clock.',
    password_length:'Password must be between 14 and 256 characters.',
    too_many_attempts:'Too many attempts. Try logging in again after 15 minutes.',
    request_rejected:'Request rejected. Reload the page and check your setup key.',
    person_exists:'A user with this name already exists.',
    token_mismatch:'Token does not belong to this user.',
    legacy_token_unavailable:'Plaintext of legacy token is not stored.',
    broker_unavailable:'Enrollment broker is temporarily unavailable.',
    delete_incomplete:'Account deletion incomplete.',
    invalid_name:'Name must be 1 to 80 characters.',
    invalid_device_name:'Device name must be 1 to 64 characters.',
    device_missing:'Device not found on this account.',
    account_missing:'User is deleted or pending deletion.',
    token_changed_outside_panel:'Token was modified outside the panel.',
    invalid_speed_limit:'Allowed speed limit range: 0.5 to 1000 Mbps.',
    login_required:'Session expired. Please sign in again.',
    invalid_date:'Invalid calendar date.',
    invalid_tariff:'Invalid tariff.',
    invalid_days:'Enter between 1 and 366 days.',
    invalid_month:'Invalid month.',
    billing_not_standard:'Payment confirmation is only available on the Standard tariff.',
    reconcile_failed:'Failed to apply access enforcement on the VPN server.',
  },
};
const errMsg=code=>(ERROR_I18N[lang]||ERROR_I18N.ru)[code]||(lang==='en'?'Request failed.':'Запрос отклонён.');

const AUDIT_I18N={
  ru:{
    device_revoked:'Доступ устройства отозван',account_renamed:'Имя пользователя изменено',
    device_renamed:'Имя устройства изменено',account_deleted:'Пользователь удалён',
    browser_forgotten:'Браузер забыт',login_success:'Успешный вход',login_failed:'Неудачная попытка входа',
    logout:'Выход',owner_initialized:'Защита панели настроена',account_created:'Пользователь создан',
    token_revealed:'Токен показан владельцу',legacy_token_imported:'Существующий токен сохранён',
    limit_updated:'Лимит скорости обновлён',limit_cleared:'Лимит скорости снят',
    billing_access_updated:'Переключён ручной доступ',billing_tariff_updated:'Изменён тариф клиента',
    billing_standard_started:'Запущен стандартный тариф',billing_payment_confirmed:'Подтверждена оплата',
    billing_calendar_updated:'Обновлён календарь доступа',
  },
  en:{
    device_revoked:'Device access revoked',account_renamed:'User renamed',
    device_renamed:'Device renamed',account_deleted:'User deleted',
    browser_forgotten:'Browser forgotten',login_success:'Login succeeded',login_failed:'Login failed',
    logout:'Logged out',owner_initialized:'Owner protection configured',account_created:'User created',
    token_revealed:'Token revealed to owner',legacy_token_imported:'Existing token imported',
    limit_updated:'Speed limit updated',limit_cleared:'Speed limit cleared',
    billing_access_updated:'Manual access toggled',billing_tariff_updated:'Tariff changed',
    billing_standard_started:'Standard tariff started',billing_payment_confirmed:'Payment confirmed',
    billing_calendar_updated:'Access calendar updated',
  },
};

function notice(message,error=false){const n=$('#notice');n.textContent=message;n.className='notice'+(error?' error':'');}
function hideNotice(){$('#notice').className='notice hidden';}
function node(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;}
function when(stamp){return stamp?new Date(stamp*1000).toLocaleString(lang==='en'?'en-GB':'ru-RU',{dateStyle:'short',timeStyle:'short'}):'—';}
function bytes(n){
  if(n>=1073741824)return (n/1073741824).toFixed(2)+(lang==='en'?' GB':' ГБ');
  if(n>=1048576)return (n/1048576).toFixed(1)+(lang==='en'?' MB':' МБ');
  return Math.round(n/1024)+(lang==='en'?' KB':' КБ');
}
function mbpsFmt(v){return (Number(v||0)).toFixed(v>=10?1:2)+(lang==='en'?' Mbps':' Мбит/с');}
function durFmt(s){s=Number(s||0);if(s<60)return s+'s';if(s<3600)return Math.floor(s/60)+'m '+s%60+'s';return Math.floor(s/3600)+'h '+Math.floor((s%3600)/60)+'m';}

function applyAuthTranslations(){
  if(sessionState&&sessionState.authenticated)return;
  const setup=Boolean(sessionState&&sessionState.setup_required);
  const rem=Boolean(sessionState&&sessionState.remembered);
  $('#page-label').textContent=t(setup?'page_setup':'page_login');
  $('#auth-title').textContent=t(setup?'auth_title_setup':'auth_title_login');
  $('#auth-subtitle').textContent=t(setup?'auth_sub_setup':(rem?'auth_sub_remembered':'auth_sub_default'));
  $('#updated').textContent=t('footer_auth');
}

function applyTranslations(){
  document.documentElement.lang=lang;
  $('#lang-toggle').textContent=lang==='ru'?'EN':'RU';
  for(const el of document.querySelectorAll('[data-i18n]')){
    const key=el.dataset.i18n;
    if(key==='list_heading'){
      const span=$('#list-total');
      el.textContent=t(key)+' ';
      if(span)el.append(span);
    }else{
      el.textContent=t(key);
    }
  }
  for(const el of document.querySelectorAll('[data-i18n-placeholder]')){
    el.placeholder=t(el.dataset.i18nPlaceholder);
  }
  for(const el of document.querySelectorAll('[data-i18n-aria]')){
    el.setAttribute('aria-label',t(el.dataset.i18nAria));
  }
  $('#page-label').textContent=t('page_'+view)||view;
  applyAuthTranslations();
  for(const b of document.querySelectorAll('.win-btn'))b.classList.toggle('selected',b.dataset.window===currentWindow);
}

async function api(path,body){
  const response=await fetch(path,{
    method:body===undefined?'GET':'POST',
    credentials:'same-origin',
    cache:'no-store',
    headers:body===undefined?{}:{'Content-Type':'application/json','X-CSRF-Token':csrf},
    body:body===undefined?undefined:JSON.stringify(body),
  });
  const data=await response.json();
  if(!response.ok){
    if(data.error==='login_required'){snapshot=null;$('#accounts').replaceChildren();$('#token-dialog').close();await initialize();}
    throw Error(errMsg(data.error));
  }
  if(data.csrf)csrf=data.csrf;
  return data;
}

function showView(name){
  view=name;
  for(const id of ['dashboard','network','stability','audit'])$('#'+id).classList.toggle('hidden',id!==name);
  for(const [id,target] of [['users-nav','dashboard'],['network-nav','network'],['stability-nav','stability'],['audit-nav','audit']])$('#'+id).classList.toggle('selected',target===name);
  $('#page-label').textContent=t('page_'+name)||name;
}

function sparkSvg(points){
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 110 20');
  svg.setAttribute('class','spark');
  if(!points||points.length<2)return svg;
  const vals=points.map(p=>(p.download_mbps||0)+(p.upload_mbps||0));
  const max=Math.max(0.1,...vals);
  const d=vals.map((v,i)=>{
    const x=(i/(vals.length-1))*108+1;
    const y=18-(v/max)*15;
    return (i===0?'M':'L')+x.toFixed(1)+' '+y.toFixed(1);
  }).join(' ');
  const path=document.createElementNS(ns,'path');
  path.setAttribute('d',d);path.setAttribute('fill','none');
  path.setAttribute('stroke','#a6d8c2');path.setAttribute('stroke-width','1.5');
  svg.append(path);
  return svg;
}

function renderLineChart(containerId,seriesList,yUnit){
  const host=$(containerId);host.replaceChildren();
  const ns='http://www.w3.org/2000/svg';
  const allPts=seriesList.flatMap(s=>s.points||[]);
  if(!allPts.length){host.append(node('div','empty',lang==='en'?'Collecting samples…':'Накопление телеметрии…'));return;}
  const W=360,H=165,P=26;
  const minTs=Math.min(...allPts.map(p=>p.ts));
  const maxTs=Math.max(minTs+1,...allPts.map(p=>p.ts));
  const maxY=Math.max(1,...allPts.map(p=>Number(p.val||0)))*1.12;
  const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.setAttribute('class','chart-svg');

  for(let g=0;g<=3;g++){
    const y=12+(H-28)*(g/3);
    const line=document.createElementNS(ns,'line');
    line.setAttribute('x1',P);line.setAttribute('x2',W-8);line.setAttribute('y1',y);line.setAttribute('y2',y);
    line.setAttribute('stroke','#382530');line.setAttribute('stroke-dasharray','2 3');
    svg.append(line);
    const lbl=document.createElementNS(ns,'text');
    lbl.setAttribute('x',2);lbl.setAttribute('y',y+3);lbl.setAttribute('fill','#9d838e');lbl.setAttribute('font-size','8');
    lbl.textContent=((maxY*(1-g/3))).toFixed(maxY<10?1:0);
    svg.append(lbl);
  }

  for(const s of seriesList){
    const pts=(s.points||[]);
    if(!pts.length)continue;
    const d=pts.map((p,i)=>{
      const x=P+((p.ts-minTs)/(maxTs-minTs))*(W-P-10);
      const y=12+(H-28)*(1-(Number(p.val||0)/maxY));
      return (i===0?'M':'L')+x.toFixed(1)+' '+y.toFixed(1);
    }).join(' ');
    const path=document.createElementNS(ns,'path');
    path.setAttribute('d',d);path.setAttribute('fill','none');
    path.setAttribute('stroke',s.color);path.setAttribute('stroke-width','1.8');
    svg.append(path);
  }
  const tip=node('div','chart-tooltip hidden','');
  const cross=document.createElementNS(ns,'line');
  cross.setAttribute('y1',10);cross.setAttribute('y2',H-16);cross.setAttribute('stroke','#ffffff44');cross.setAttribute('class','hidden');
  svg.append(cross);
  svg.addEventListener('mousemove',e=>{
    const rect=svg.getBoundingClientRect();
    const ratio=Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));
    const targetTs=minTs+ratio*(maxTs-minTs);
    const x=P+ratio*(W-P-10);
    cross.setAttribute('x1',x);cross.setAttribute('x2',x);cross.classList.remove('hidden');
    const parts=seriesList.map(s=>{
      const pts=s.points||[];
      if(!pts.length)return null;
      let best=pts[0];
      for(const p of pts)if(Math.abs(p.ts-targetTs)<Math.abs(best.ts-targetTs))best=p;
      return `${s.label}: ${Number(best.val||0).toFixed(2)} ${yUnit}`;
    }).filter(Boolean);
    tip.textContent=when(Math.round(targetTs))+' · '+parts.join(' | ');
    tip.classList.remove('hidden');
  });
  svg.addEventListener('mouseleave',()=>{tip.classList.add('hidden');cross.classList.add('hidden');});
  host.append(svg,tip);
}

function renderBarChart(containerId,buckets){
  const host=$(containerId);host.replaceChildren();
  const ns='http://www.w3.org/2000/svg';
  if(!buckets||!buckets.length){host.append(node('div','empty',t('no_incidents')));return;}
  const W=720,H=155,P=24;
  const maxY=Math.max(1,...buckets.map(b=>(b.crit||0)+(b.warn||0)+(b.info||0)));
  const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.setAttribute('class','chart-svg');
  const bw=Math.max(4,Math.min(26,((W-P*2)/buckets.length)-3));
  buckets.forEach((b,idx)=>{
    const x=P+idx*((W-P*2)/buckets.length);
    let yBottom=H-18;
    for(const [key,color] of [['info','#a6d8c2'],['warn','#f0b86e'],['crit','#e26d5a']]){
      const val=b[key]||0;
      if(!val)continue;
      const h=(val/maxY)*(H-34);
      const rect=document.createElementNS(ns,'rect');
      rect.setAttribute('x',x.toFixed(1));rect.setAttribute('y',(yBottom-h).toFixed(1));
      rect.setAttribute('width',bw.toFixed(1));rect.setAttribute('height',Math.max(2,h).toFixed(1));
      rect.setAttribute('fill',color);rect.setAttribute('rx','2');
      svg.append(rect);
      yBottom-=h;
    }
  });
  host.append(svg);
}

function effectiveLimit(limits,accId,devId){
  const devLim=(limits.devices||{})[devId]||null;
  const accLim=(limits.accounts||{})[accId]||null;
  const resolveDir=key=>{
    if(devLim&&devLim[key]!=null)return [devLim[key],'device'];
    if(devLim&&devLim.unlimited===true)return [475,'device_unlimited'];
    if(accLim&&accLim[key]!=null)return [accLim[key],'account'];
    if(accLim&&accLim.unlimited===true)return [475,'account_unlimited'];
    return [200,'default'];
  };
  const [dn,dnSrc]=resolveDir('download_mbps');
  const [up,upSrc]=resolveDir('upload_mbps');
  const isDefault=dnSrc==='default'&&upSrc==='default';
  const unlimited=dnSrc.endsWith('_unlimited')&&upSrc.endsWith('_unlimited');
  return {
    download_mbps:dn,
    upload_mbps:up,
    isDefault,
    unlimited,
    hasDeviceOverride:dnSrc==='device'||dnSrc==='device_unlimited'||upSrc==='device'||upSrc==='device_unlimited',
  };
}

function formatLimitPill(lim){
  if(!lim)return null;
  if(lim.isDefault)return t('default_200_badge');
  if(lim.unlimited)return t('uncapped_475_badge');
  const dl=lim.download_mbps!=null?'↓'+lim.download_mbps:'∞';
  const ul=lim.upload_mbps!=null?'↑'+lim.upload_mbps:'∞';
  return `⚡ ${dl} / ${ul} ${lang==='en'?'Mbps':'Мбит/с'}`;
}

function openLimitModal(target){
  limitTarget=target;
  $('#limit-title').textContent=t('speed_limit')+' · '+target.title;
  const form=$('#limit-form');
  form.dataset.unlimited=target.unlimited?'1':'';
  if(target.unlimited){
    form.elements.download_mbps.value='';
    form.elements.upload_mbps.value='';
  }else{
    form.elements.download_mbps.value=target.download_mbps??'';
    form.elements.upload_mbps.value=target.upload_mbps??'';
  }
  $('#limit-dialog').showModal();
}

function renderShaperBanner(){
  const banner=$('#shaper-policy-banner');
  if(!banner)return;
  const sp=(snapshot&&snapshot.shaper_policy)||(clientAnalytics&&clientAnalytics.shaper_policy)||(serverAnalytics&&serverAnalytics.shaper_policy)||null;
  if(!sp){banner.classList.add('hidden');return;}
  banner.classList.remove('hidden');
  banner.replaceChildren();
  const unit=lang==='en'?' Mbps':' Мбит/с';
  const items=[
    [t('shaper_root_lbl'),(sp.root_cap_mbps??475)+unit],
    [t('shaper_def_lbl'),(sp.default_limit_mbps??200)+unit],
    [t('shaper_mode_lbl'),sp.fair_share_active?'HTB + fq_codel':'off'],
    [t('shaper_ctrl_lbl'),`${sp.control_class_drops??0} ${lang==='en'?'drops':'потерь'}`],
    [t('shaper_clients_lbl'),String(sp.active_shaped_clients??0)],
  ];
  for(const [lbl,val] of items){
    const box=node('div','sb-item');
    box.append(node('span','',lbl),node('strong','',val));
    banner.append(box);
  }
}

function billingStatusBadge(b){
  if(!b)return ['',''];
  if(b.status==='grace_unpaid')return ['warn',t('status_grace_unpaid')];
  if(b.status==='suspended_unpaid')return ['crit',t('status_suspended_unpaid')];
  if(b.status==='suspended_calendar')return ['crit',t('status_suspended_calendar')];
  if(b.status==='disabled_by_admin')return ['off',t('status_disabled_by_admin')];
  if(b.status==='active_paid')return ['paid',t('status_active_paid')];
  if(b.status==='active_custom')return ['paid',t('status_active_custom')];
  return ['',t('status_active_infinite')];
}

function formatMonthLabel(year,month){
  const months=t('cal_months').split(',');
  return (months[month-1]||String(month))+' '+year;
}

function shiftMonth(ym,delta){
  const [y,m]=ym.split('-').map(Number);
  const dt=new Date(y,m-1+delta,1);
  return dt.getFullYear()+'-'+String(dt.getMonth()+1).padStart(2,'0');
}

async function loadBillingMonth(accountId,monthStr){
  const r=await api('/api/billing/'+accountId+'/calendar?month='+encodeURIComponent(monthStr));
  if(billingModalState&&billingModalState.accountId===accountId){
    billingModalState.billing=r.billing;
    billingModalState.month=String(r.billing.calendar.year)+'-'+String(r.billing.calendar.month).padStart(2,'0');
    renderBillingModal();
  }
}

function renderBillingModal(){
  if(!billingModalState||!billingModalState.billing)return;
  const {accountId,name,billing:b}=billingModalState;
  $('#billing-title').textContent=t('btn_calendar_tariff')+' · '+name;
  const sw=$('#billing-access-switch');
  sw.className='access-switch '+(b.access_enabled?'on':'off');
  sw.setAttribute('aria-checked',String(Boolean(b.access_enabled)));
  sw.querySelector('span').textContent=t(b.access_enabled?'master_access_on':'master_access_off');

  for(const btn of document.querySelectorAll('.tariff-btn')){
    btn.classList.toggle('selected',btn.dataset.tariff===b.tariff);
  }
  $('#billing-mark-paid').classList.toggle('hidden',b.tariff!=='standard');
  $('#billing-unpaid-alert').classList.toggle('hidden',!b.unpaid_notice);

  const summary=$('#billing-summary');
  summary.replaceChildren();
  const [,statusTxt]=billingStatusBadge(b);
  const daysTxt=b.remaining_days==null?t('billing_unlimited_days'):String(b.remaining_days);
  const nextTxt=b.tariff==='standard'?(b.in_grace?(b.grace_until||'—'):(b.next_payment_date||'—')):(b.paid_until||'—');
  const nextLbl=b.tariff==='standard'?(b.in_grace?t('billing_grace_until'):t('billing_next_pay')):t('billing_paid_until');
  for(const [lbl,val] of [[t('billing_status_lbl'),statusTxt],[t('billing_days_left'),daysTxt],[nextLbl,nextTxt]]){
    const box=node('div','bs-box');
    box.append(node('span','',lbl),node('strong','',val));
    summary.append(box);
  }

  const cal=b.calendar||{year:2026,month:12,days:[]};
  const ym=String(cal.year)+'-'+String(cal.month).padStart(2,'0');
  billingModalState.month=ym;
  $('#cal-month-label').textContent=formatMonthLabel(cal.year,cal.month);

  const grid=$('#cal-grid');
  grid.replaceChildren();
  if(cal.days.length){
    const firstDate=new Date(cal.year,cal.month-1,1);
    const offset=(firstDate.getDay()+6)%7;
    for(let i=0;i<offset;i++)grid.append(node('div','cal-empty'));
    for(const day of cal.days){
      const dayNum=Number(day.date.split('-')[2]);
      const cls='cal-day state-'+day.state+(day.date===b.today?' is-today':'');
      const btn=node('button',cls,String(dayNum));
      btn.type='button';
      btn.dataset.date=day.date;
      btn.addEventListener('click',()=>perform(btn,async()=>{
        const nextState=day.state==='paid'?'off':'paid';
        const r=await api('/api/billing/'+accountId+'/calendar/toggle',{date:day.date,state:nextState});
        billingModalState.billing=r.billing;
        if(billingModalState.month!==String(r.billing.calendar.year)+'-'+String(r.billing.calendar.month).padStart(2,'0')){
          await loadBillingMonth(accountId,billingModalState.month);
        }else{
          renderBillingModal();
        }
        await loadAll();
        notice(t('notice_calendar_updated'));
      }));
      grid.append(btn);
    }
  }
}

function openBillingModal(account){
  const b=account.billing;
  if(!b)return;
  const cal=b.calendar||{year:2026,month:12};
  billingModalState={
    accountId:account.id,
    name:account.name,
    month:String(cal.year)+'-'+String(cal.month).padStart(2,'0'),
    billing:b,
  };
  renderBillingModal();
  $('#billing-dialog').showModal();
}

function renderUsers(){
  if(!snapshot)return;
  const accounts=snapshot.accounts;
  const connections=snapshot.connections;
  const limits=snapshot.limits||{accounts:{},devices:{}};
  const cMap=(clientAnalytics&&clientAnalytics.devices)||{};

  $('#count-users').textContent=accounts.length;
  $('#count-devices').textContent=accounts.reduce((n,a)=>n+a.devices.length,0);
  $('#count-online').textContent=connections.available?connections.items.filter(s=>s.state==='ESTABLISHED').length:'—';
  $('#online-note').textContent=connections.available?(lang==='en'?'Live from VPN server':'По данным VPN-сервера'):(lang==='en'?'Partial data':'Часть данных недоступна');
  $('#list-total').textContent=accounts.length;

  let totDl=0,totUl=0;
  for(const dev of Object.values(cMap)){totDl+=dev.download_mbps||0;totUl+=dev.upload_mbps||0;}
  $('#total-throughput').textContent=`↓ ${totDl.toFixed(1)} / ↑ ${totUl.toFixed(1)}`;
  $('#throughput-note').textContent=lang==='en'?'↓ Download · ↑ Upload (Mbps)':'↓ Скачивание · ↑ Отдача (Мбит/с)';

  const link=snapshot.health&&snapshot.health.link;
  const sla=serverAnalytics&&serverAnalytics.link?serverAnalytics.link:null;
  const avail=(incidentAnalytics&&incidentAnalytics.kpis)?incidentAnalytics.kpis.availability_pct:null;
  $('#kpi-sla').textContent=(avail!=null?avail.toFixed(2)+'%':'—')+(link?' · '+link.mode:'');
  $('#kpi-sla-note').textContent=(sla&&sla.rtt_ms!=null)?`RTT ${sla.rtt_ms} ms`:'HSVDS ↔ Estonia';
  renderShaperBanner();

  const container=$('#accounts');container.replaceChildren();
  const search=$('#search').value.toLocaleLowerCase('ru');
  const visible=accounts.filter(a=>a.name.toLocaleLowerCase('ru').includes(search));
  if(!visible.length){
    container.append(node('div','empty',search?(lang==='en'?'No matches found.':'Ничего не найдено.'):(lang==='en'?'No users yet.':'Пока нет пользователей.')));
    return;
  }

  for(const a of visible){
    const card=node('article','user-card');
    const top=node('div','user-top');
    top.append(node('div','avatar',a.name.trim().split(/\s+/).slice(0,2).map(x=>x[0]).join('').toLocaleUpperCase('ru')));
    const info=node('div','user-info');
    info.append(node('h3','user-name',a.name),node('div','token-hint','EVN1-•••••••• · ID '+a.token_hint));

    const accLim=(limits.accounts||{})[a.id]||null;
    let accDl=0,accUl=0,accShare=0;
    for(const d of a.devices){
      const cd=cMap[d.id];
      if(cd){accDl+=cd.download_mbps||0;accUl+=cd.upload_mbps||0;accShare+=cd.load_share_pct||0;}
    }
    const metricsBar=node('div','user-metrics');
    metricsBar.append(node('span','badge proto',`↓ ${mbpsFmt(accDl)}  ↑ ${mbpsFmt(accUl)}`));
    if(accShare>0)metricsBar.append(node('span','badge',`${t('load_share')}: ${accShare.toFixed(1)}%`));
    const accEff=effectiveLimit(limits,a.id,'');
    const accPill=formatLimitPill(accEff);
    if(accPill)metricsBar.append(node('span','badge '+(accEff.isDefault?'limit-default':'limit'),accPill));
    const b=a.billing||{access_enabled:Boolean(a.enabled),vpn_allowed:Boolean(a.enabled),tariff:'infinite',tariff_label:t('tariff_infinite'),status:a.enabled?'active_infinite':'disabled_by_admin',in_grace:false,unpaid_notice:false,unpaid_text:'',remaining_days:null,calendar:null};
    const tariffKey='tariff_'+b.tariff;
    metricsBar.append(node('span','badge tariff-'+b.tariff,t(tariffKey)));
    if(b.remaining_days!=null)metricsBar.append(node('span','badge',`${t('billing_days_left')}: ${b.remaining_days}`));
    info.append(metricsBar);

    const [stCls,stTxt]=billingStatusBadge(b);
    top.append(info,node('span','badge'+(stCls?' '+stCls:''),a.delete_pending?t('deleting'):stTxt));

    const accessBtn=node('button','access-switch '+(b.access_enabled?'on':'off'));
    accessBtn.type='button';
    accessBtn.setAttribute('role','switch');
    accessBtn.setAttribute('aria-checked',String(Boolean(b.access_enabled)));
    accessBtn.disabled=Boolean(a.delete_pending);
    accessBtn.append(node('i','dot'),node('span','',t(b.access_enabled?'master_access_on':'master_access_off')));
    accessBtn.addEventListener('click',()=>perform(accessBtn,async()=>{
      const next=!b.access_enabled;
      await api('/api/billing/'+a.id+'/access',{enabled:next});
      await loadAll();
      notice(t(next?'notice_access_enabled':'notice_access_disabled'));
    }));
    top.append(accessBtn);

    if(b.tariff==='standard'&&(b.in_grace||b.status==='suspended_unpaid')){
      const payBtn=node('button','primary compact pay-btn',t('btn_mark_paid'));
      payBtn.disabled=Boolean(a.delete_pending);
      payBtn.addEventListener('click',()=>perform(payBtn,async()=>{
        await api('/api/billing/'+a.id+'/mark-paid',{});
        await loadAll();
        notice(t('notice_payment_confirmed'));
      }));
      top.append(payBtn);
    }

    const calBtn=node('button','quiet',t('btn_calendar_tariff'));
    calBtn.disabled=Boolean(a.delete_pending)||!a.billing;
    calBtn.addEventListener('click',()=>openBillingModal(a));
    top.append(calBtn);

    const limitBtn=node('button','quiet',t('speed_limit'));
    limitBtn.disabled=Boolean(a.delete_pending);
    limitBtn.addEventListener('click',()=>openLimitModal({
      path:'/api/limits/account/'+a.id,
      title:a.name,
      download_mbps:accLim?accLim.download_mbps:null,
      upload_mbps:accLim?accLim.upload_mbps:null,
      unlimited:Boolean(accLim&&accLim.unlimited),
    }));
    top.append(limitBtn);

    const action=node('button','quiet',lang==='en'?'Reveal':'Показать токен');
    action.disabled=!a.token_available||Boolean(a.delete_pending);
    action.addEventListener('click',()=>perform(action,async()=>{const r=await api('/api/accounts/'+a.id+'/reveal',{});showToken(a.name,r.token);}));
    const copy=node('button','quiet',lang==='en'?'Copy':'Скопировать');
    copy.disabled=action.disabled;
    copy.addEventListener('click',()=>perform(copy,()=>copyAccountToken(a)));
    top.append(action,copy);
    if(!a.token_available){
      const importButton=node('button','quiet',lang==='en'?'Import token':'Добавить старый токен');
      importButton.disabled=Boolean(a.delete_pending);
      importButton.addEventListener('click',()=>{importId=a.id;$('#import-form').reset();$('#import-dialog').showModal();});
      top.append(importButton);
    }
    const rename=node('button','quiet',lang==='en'?'Rename':'Переименовать токен');
    rename.disabled=Boolean(a.delete_pending);
    rename.addEventListener('click',()=>openRename('/api/accounts/'+a.id+'/rename',a.name,false));
    const remove=node('button','quiet danger',a.delete_pending?t('finish_delete'):(lang==='en'?'Delete':'Удалить'));
    remove.addEventListener('click',()=>{deleteId=a.id;$('#delete-name').textContent=a.name;$('#delete-error').classList.add('hidden');$('#delete-dialog').showModal();});
    top.append(rename,remove);
    card.append(top);

    const list=node('div','device-list');
    if(!a.devices.length)list.append(node('div','empty-device',lang==='en'?'No devices enrolled yet.':'Устройств пока нет.'));
    for(const d of a.devices){
      const sessions=connections.items.filter(s=>s.identity===d.identity);
      const online=!d.disabled&&sessions.some(s=>s.state==='ESTABLISHED');
      const statusKnown=connections.sources?Boolean(connections.sources[d.type||'ikev2']):connections.available;
      const cd=cMap[d.id]||null;
      const effLim=effectiveLimit(limits,a.id,d.id);

      const row=node('div','device-row');
      const title=node('div','device-name',d.name||d.identity);
      const vip=d.address||(sessions.map(s=>s.virtual_ips.join(', ')).filter(Boolean).join(' · '))||(cd&&cd.virtual_ip)||'';
      const protoLabel=(d.type==='wireguard'?'WG':'IKEv2')+(vip?' · '+vip:'');
      const uptimeTxt=cd&&cd.uptime_s!=null?(' · '+durFmt(cd.uptime_s)):(cd&&cd.handshake_at?(' · '+when(cd.handshake_at)):'');
      title.append(node('small','',protoLabel+(online?uptimeTxt:(' · '+when(d.enrolled)))));
      const limPill=formatLimitPill(effLim);
      if(limPill){
        const suffix=(!effLim.isDefault&&!effLim.hasDeviceOverride)?t('acc_suffix'):'';
        title.append(node('span','badge '+(effLim.isDefault?'limit-default':'limit'),limPill+suffix));
      }
      if(cd&&(cd.throttled_drops>0||cd.throttled_overlimits>0)){
        title.append(node('span','badge warn',`${t('throttled')}: ${cd.throttled_overlimits} / drop ${cd.throttled_drops}`));
      }

      // Accurate direction: server bytes_out = client download (↓), server bytes_in = client upload (↑)
      const dlBytes=cd?cd.download_window_bytes:sessions.reduce((n,s)=>n+s.children.reduce((v,c)=>v+c.bytes_out,0),0);
      const ulBytes=cd?cd.upload_window_bytes:sessions.reduce((n,s)=>n+s.children.reduce((v,c)=>v+c.bytes_in,0),0);
      const dlRate=cd?cd.download_mbps:0;
      const ulRate=cd?cd.upload_mbps:0;
      const traffic=node('div','traffic',`↓ ${mbpsFmt(dlRate)}  ↑ ${mbpsFmt(ulRate)}`);
      traffic.append(node('small','',`${currentWindow}: ↓ ${bytes(dlBytes)} · ↑ ${bytes(ulBytes)}`));

      const loadCol=node('div','load-wrap');
      const share=cd?cd.load_share_pct:0;
      loadCol.append(node('span','',`${t('load_share')}: ${share.toFixed(1)}%`));
      const bar=node('div','load-bar');const fill=document.createElement('i');fill.style.width=Math.min(100,share)+'%';bar.append(fill);
      loadCol.append(bar,sparkSvg(cd?cd.history:[]));

      const statusBadge=node('span','badge'+(online?'':' off'),d.revoke_pending?t('revoking'):(d.disabled?t('revoked'):(statusKnown?(online?t('online'):t('offline')):t('unknown'))));

      const devLimBtn=node('button','quiet',lang==='en'?'Limit':'Лимит');
      devLimBtn.disabled=Boolean(a.delete_pending)||Boolean(d.disabled);
      devLimBtn.addEventListener('click',()=>openLimitModal({
        path:'/api/limits/device/'+a.id+'/'+d.id,
        title:(d.name||d.identity),
        download_mbps:effLim.isDefault||effLim.unlimited?null:effLim.download_mbps,
        upload_mbps:effLim.isDefault||effLim.unlimited?null:effLim.upload_mbps,
        unlimited:effLim.unlimited,
      }));

      const renameDevice=node('button','quiet',lang==='en'?'Rename':'Переименовать');
      renameDevice.disabled=Boolean(a.delete_pending);
      renameDevice.addEventListener('click',()=>openRename('/api/accounts/'+a.id+'/devices/'+d.id+'/rename',d.name||d.identity,true));

      const revoke=node('button','quiet danger',d.revoke_pending?t('finish_revoke'):(lang==='en'?'Revoke':'Отозвать'));
      revoke.disabled=Boolean(a.delete_pending)||(Boolean(d.disabled)&&!d.revoke_pending);
      revoke.addEventListener('click',()=>{
        if(!window.confirm((lang==='en'?'Revoke access for ':'Отозвать доступ устройства «')+(d.name||d.identity)+(lang==='en'?'?':'»?')))return;
        perform(revoke,async()=>{try{await api('/api/accounts/'+a.id+'/devices/'+d.id+'/revoke',{confirm:true});notice(t('notice_device_revoked'));}finally{await loadAll();}});
      });

      row.append(title,traffic,loadCol,statusBadge,devLimBtn,renameDevice,revoke);
      list.append(row);
    }
    card.append(list);
    container.append(card);
  }
}

function renderNodeCard(title,data){
  const card=node('article','node-card');
  const head=node('div','node-head');
  head.append(node('h2','',title),node('span','badge'+(data&&data.online?'':' crit'),data&&data.online?'ONLINE':'OFFLINE'));
  card.append(head);
  if(!data){card.append(node('div','empty',lang==='en'?'No telemetry yet.':'Нет данных телеметрии.'));return card;}
  const kv=node('div','kv-grid');
  const cpuBox=node('div','kv-box');cpuBox.append(node('span','','CPU'),node('strong','',`${Number(data.cpu_pct||0).toFixed(1)}%`),node('small','',`usr ${data.cpu_user_pct||0}% · sys ${data.cpu_sys_pct||0}% · softirq ${data.cpu_softirq_pct||0}% · steal ${data.cpu_steal_pct||0}%`));
  const memBox=node('div','kv-box');memBox.append(node('span','','RAM / LoadAvg'),node('strong','',`${data.ram_used_mb||0} / ${data.ram_total_mb||0} MB`),node('small','',`Load ${Number(data.load1||0).toFixed(2)} / ${Number(data.load5||0).toFixed(2)} / ${Number(data.load15||0).toFixed(2)}`));
  const diskBox=node('div','kv-box');diskBox.append(node('span','','Disk /'),node('strong','',`${Number(data.disk_pct||0).toFixed(1)}%`),node('small','',`${data.disk_used_gb||0} / ${data.disk_total_gb||0} GB`));
  const sessBox=node('div','kv-box');sessBox.append(node('span','',lang==='en'?'Sessions':'Сессии'),node('strong','',`WG ${data.sessions_wg||0} · IKE ${data.sessions_ikev2||0} · RS ${data.sessions_tunnel_rs||0}`),node('small','',`NIC ↓ ${Number(data.nic_rx_mbps||0).toFixed(2)} ↑ ${Number(data.nic_tx_mbps||0).toFixed(2)} Mbps`));
  kv.append(cpuBox,memBox,diskBox,sessBox);
  card.append(kv);

  const nics=data.nics||{};
  if(Object.keys(nics).length){
    const tbl=document.createElement('table');tbl.className='nic-table';
    const hdr=document.createElement('tr');
    for(const h of ['NIC','RX Mbps','TX Mbps','Drops','Errs']){const th=document.createElement('th');th.textContent=h;hdr.append(th);}
    tbl.append(hdr);
    for(const [nic,st] of Object.entries(nics)){
      const tr=document.createElement('tr');
      for(const v of [nic,Number(st.rx_mbps||0).toFixed(2),Number(st.tx_mbps||0).toFixed(2),st.drops||0,st.errors||0]){
        const td=document.createElement('td');td.textContent=v;tr.append(td);
      }
      tbl.append(tr);
    }
    card.append(tbl);
  }
  const units=data.units||{};
  const chips=node('div','unit-chips');
  for(const [uname,u] of Object.entries(units)){
    const st=u.active||'unknown';
    const cls='unit-chip'+(st==='active'?'':(st==='unknown'?' unk':' bad'));
    const rst=u.restarts?` ↻${u.restarts}`:'';
    chips.append(node('span',cls,`${uname.replace('evgenium-','')}:${st}${rst}`));
  }
  card.append(chips);
  return card;
}

function renderNetwork(){
  if(!snapshot)return;
  const h=snapshot.health;
  const root=$('#network-cards');root.replaceChildren();
  const link=h.link;
  const age=link?Math.max(0,Math.round(Date.now()/1000-Date.parse(link.utc)/1000)):null;
  const fresh=age!==null&&age<90;
  const cards=[
    ['HSVDS',h.services.strongswan==='active'?'VPN OK':'Check','RAM free '+h.memory_available_mib+' MiB · load '+h.load_average.map(n=>n.toFixed(2)).join(' / ')],
    [lang==='en'?'HSVDS ↔ Estonia':'Связь с Эстонией',fresh?(link.inner_ok?(link.mode||'link')+' OK':'DOWN'):'No fresh data',link?`${when(Math.round(Date.parse(link.utc)/1000))} · egress ${link.last_egress_ok?'OK':'FAIL'}`:'—'],
    ['evgenium-link-rs',h.services['evgenium-link-rs']==='active'?'ACTIVE':(h.services['evgenium-link-rs']||'—'),'Raw IPv4 AEAD tunnel'],
    ['Resource Guard',h.resource_hold?'HOLD':'Normal',when(h.sampled_at)],
  ];
  for(const [title,value,detail] of cards){const card=node('article','network-card');card.append(node('h2','',title),node('strong','',value),node('small','',detail));root.append(card);}

  const srv=serverAnalytics||{nodes:{},link:null,series:{servers:{hsvds:[],estonia:[]},link:[]}};
  const nodesWrap=$('#server-nodes');nodesWrap.replaceChildren();
  nodesWrap.append(renderNodeCard('HSVDS (Russia Ingress)',(srv.nodes||{}).hsvds),renderNodeCard('Estonia (Exit VPS)',(srv.nodes||{}).estonia));

  const lp=$('#link-panel');lp.replaceChildren();
  const lk=srv.link;
  lp.append(node('h2','',lang==='en'?'Interserver Channel HSVDS ↔ Estonia':'Межсерверный канал HSVDS ↔ Estonia'));
  if(lk){
    const grid=node('div','link-stats');
    const items=[
      ['Mode',lk.mode+(lk.endpoint_matches_mode?' ✓':' ⚠')],
      ['RX / TX',`${Number(lk.rx_mbps||0).toFixed(2)} / ${Number(lk.tx_mbps||0).toFixed(2)} Mbps`],
      ['Probe / Tun RTT',`${lk.rtt_ms??'—'} / ${lk.tunnel_rtt_ms??'—'} ms`],
      ['Loss / FEC rec',`${lk.loss_delta||0} / ${lk.fec_recovered_delta||0}`],
      ['AEAD / Replay / SendErr',`${lk.aead_err_delta||0} / ${lk.replay_drop_delta||0} / ${lk.send_err_delta||0}`],
      ['Peer Ready / Handshakes',`${lk.peer_ready?'YES':'NO'} / ${lk.handshakes||0}`],
    ];
    for(const [k,v] of items){const b=node('div','kv-box');b.append(node('span','',k),node('strong','',v));grid.append(b);}
    lp.append(grid);
  }else{
    lp.append(node('p','',lang==='en'?'Waiting for evgenium-telemetry samples…':'Ожидаем данные от evgenium-telemetry…'));
  }

  const lSeries=(srv.series&&srv.series.link)||[];
  const sSeries=(srv.series&&srv.series.servers)||{hsvds:[],estonia:[]};
  renderLineChart('#chart-link-speed',[
    {label:'RX',color:'#a6d8c2',points:lSeries.map(p=>({ts:p.ts,val:p.rx_mbps}))},
    {label:'TX',color:'#ff586d',points:lSeries.map(p=>({ts:p.ts,val:p.tx_mbps}))},
  ],'Mbps');
  renderLineChart('#chart-cpu',[
    {label:'HSVDS',color:'#ff586d',points:(sSeries.hsvds||[]).map(p=>({ts:p.ts,val:p.cpu_pct}))},
    {label:'Estonia',color:'#a6d8c2',points:(sSeries.estonia||[]).map(p=>({ts:p.ts,val:p.cpu_pct}))},
  ],'%');
  renderLineChart('#chart-rtt',[
    {label:'RTT',color:'#f0b86e',points:lSeries.map(p=>({ts:p.ts,val:p.rtt_ms||0}))},
    {label:'Loss',color:'#e26d5a',points:lSeries.map(p=>({ts:p.ts,val:p.loss_delta||0}))},
  ],'');

  const pm=$('#paths-matrix');pm.replaceChildren();
  pm.append(node('h2','',t('paths_title')));
  const paths=(lk&&lk.paths)||{};
  if(!Object.keys(paths).length){
    pm.append(node('p','',lang==='en'?'Path probe matrix will appear after telemetry sync.':'Матрица путей появится после синхронизации телеметрии.'));
  }else{
    const grid=node('div','paths-grid');
    for(const [pname,pval] of Object.entries(paths)){
      const pill=node('div','path-pill'+(pval.ok?'':' down'));
      pill.append(node('strong','',pname+(pval.ok?' ✓':' ✕')),node('span','',(pval.ms!=null?pval.ms+' ms · ':'')+(pval.reason||'')));
      grid.append(pill);
    }
    pm.append(grid);
  }
}

function renderStability(){
  const data=incidentAnalytics||{kpis:{availability_pct:100,mtbf_s:86400,total:0,open:0,crit:0,warn:0,info:0},histogram:[],items:[]};
  const k=data.kpis;
  const kpiWrap=$('#stability-kpis');kpiWrap.replaceChildren();
  for(const [lbl,val,sub] of [
    ['Availability SLA',k.availability_pct.toFixed(2)+'%',currentWindow],
    ['MTBF',durFmt(k.mtbf_s),lang==='en'?'Mean time between issues':'Среднее время без сбоев'],
    [lang==='en'?'Incidents':'Инциденты',`${k.total} (${k.open} open)`,`Crit ${k.crit} · Warn ${k.warn} · Info ${k.info}`],
    [lang==='en'?'By Component':'По компонентам',Object.keys(k.by_component||{}).length?Object.entries(k.by_component).map(([c,n])=>`${c}:${n}`).join(' · '):'0','Zero-Destination'],
  ]){
    const art=document.createElement('article');
    art.append(node('span','',lbl),node('strong','',String(val)),node('small','',sub));
    kpiWrap.append(art);
  }

  renderBarChart('#chart-incidents',data.histogram);

  const list=$('#incident-list');list.replaceChildren();
  if(!data.items.length){list.append(node('div','empty',t('no_incidents')));return;}
  for(const it of data.items){
    const card=node('article','incident-card '+it.severity);
    const top=node('div','incident-top');
    const title=lang==='en'?it.title_en:it.title_ru;
    const detail=lang==='en'?it.detail_en:it.detail_ru;
    top.append(node('h3','',title));
    const meta=node('div','incident-meta');
    meta.append(
      node('span','badge '+(it.severity==='crit'?'crit':(it.severity==='warn'?'warn':'')),it.severity.toUpperCase()),
      node('span','badge proto',it.node+' / '+it.component),
      node('span','',when(it.ts_start)+(it.resolved?(' · '+durFmt(it.duration_s)):' · OPEN')),
    );
    top.append(meta);
    card.append(top,node('p','',detail+(it.recovery_action?' ['+it.recovery_action+']':'')));
    list.append(card);
  }
}

async function loadIncidents(){
  const sev=$('#filter-severity').value;
  const comp=$('#filter-component').value;
  const nd=$('#filter-node').value;
  incidentAnalytics=await api(`/api/analytics/incidents?window=${encodeURIComponent(currentWindow)}&severity=${encodeURIComponent(sev)}&component=${encodeURIComponent(comp)}&node=${encodeURIComponent(nd)}`);
  renderStability();
}

async function loadAll(){
  const [dash,cAn,sAn,iAn]=await Promise.all([
    api('/api/dashboard'),
    api('/api/analytics/clients?window='+encodeURIComponent(currentWindow)).catch(()=>null),
    api('/api/analytics/servers?window='+encodeURIComponent(currentWindow)).catch(()=>null),
    api('/api/analytics/incidents?window='+encodeURIComponent(currentWindow)).catch(()=>null),
  ]);
  snapshot=dash;
  if(cAn)clientAnalytics=cAn;
  if(sAn)serverAnalytics=sAn;
  if(iAn)incidentAnalytics=iAn;
  renderUsers();
  renderNetwork();
  if(view==='stability')renderStability();
  if(billingModalState&&$('#billing-dialog').open){
    const acc=(snapshot.accounts||[]).find(x=>x.id===billingModalState.accountId);
    if(acc&&acc.billing){
      const curYm=String(acc.billing.calendar.year)+'-'+String(acc.billing.calendar.month).padStart(2,'0');
      if(billingModalState.month===curYm){
        billingModalState.billing=acc.billing;
        renderBillingModal();
      }else{
        loadBillingMonth(billingModalState.accountId,billingModalState.month).catch(()=>{});
      }
    }
  }
  $('#updated').textContent=(lang==='en'?'Updated ':'Обновлено ')+when(snapshot.health.sampled_at);
}

async function loadDashboard(){await loadAll();}

function showToken(name,token){$('#token-title').textContent=name+' · '+t('token_word');$('#token-value').value=token;$('#token-dialog').showModal();clearTimeout(clearTokenTimer);clearTokenTimer=setTimeout(()=>$('#token-dialog').close(),60000);}

async function copyAccountToken(account){
  const result=api('/api/accounts/'+account.id+'/reveal',{});
  try{
    if(navigator.clipboard&&navigator.clipboard.write&&window.ClipboardItem){
      await navigator.clipboard.write([new ClipboardItem({'text/plain':result.then(r=>new Blob([r.token],{type:'text/plain'}))})]);
    }else{const data=await result;await navigator.clipboard.writeText(data.token);}
    notice(t('notice_token_copied'));
  }catch(error){
    const data=await result;showToken(account.name,data.token);$('#token-value').select();
    notice(t('notice_press_ctrl_c'),true);
  }
}

let auditItemsCache=null;
function renderAudit(){
  const labels=AUDIT_I18N[lang]||AUDIT_I18N.ru;
  const root=$('#audit-list');root.replaceChildren();
  const items=auditItemsCache||[];
  for(const item of items){
    const row=node('div','audit-row');
    row.append(node('time','',when(item.ts)),node('span','',labels[item.event]||item.event),node('code','',item.subject?item.subject.slice(0,12)+'…':''));
    root.append(row);
  }
  if(!items.length)root.append(node('div','empty',t('no_audit')));
}

async function loadAudit(){
  const data=await api('/api/audit');
  auditItemsCache=data.items||[];
  renderAudit();
}

async function initialize(){
  applyTranslations();
  const state=await api('/api/session');
  sessionState=state;
  $('#auth').classList.toggle('hidden',state.authenticated);
  $('#logout').classList.toggle('hidden',!state.authenticated);
  $('#forget-browser').classList.toggle('hidden',!state.remembered);
  const password=$('#login-form').elements.password;
  password.disabled=Boolean(state.remembered);password.required=!state.remembered;
  $('#login-password').classList.toggle('hidden',Boolean(state.remembered));
  if(state.authenticated){
    showView(view);
    await loadAll();
    if(view==='audit')await loadAudit();
    if(view==='stability')await loadIncidents();
  }else{
    for(const id of ['dashboard','network','stability','audit'])$('#'+id).classList.add('hidden');
    applyAuthTranslations();
    $('#bootstrap-form').classList.toggle('hidden',!state.setup_required);
    $('#login-form').classList.toggle('hidden',state.setup_required);
    $('#setup-form').classList.add('hidden');
  }
}

function openRename(path,name,device){
  renamePath=path;$('#rename-title').textContent=device?t('rename_device_title'):t('rename_user_title');
  $('#rename-hint').textContent=device?t('rename_device_hint'):t('rename_user_hint');
  const input=$('#rename-form').elements.name;input.maxLength=device?64:80;input.value=name;$('#rename-dialog').showModal();input.focus();input.select();
}

async function perform(button,task){hideNotice();button.disabled=true;try{await task();}catch(e){notice(e.message,true);}finally{button.disabled=false;}}
function form(id,task){$(id).addEventListener('submit',event=>{event.preventDefault();const f=event.currentTarget;perform(f.querySelector('[type=submit]'),async()=>{const old=f.querySelector('.form-error');if(old)old.remove();try{await task(Object.fromEntries(new FormData(f)),f);}catch(e){const error=node('p','form-error',e.message);error.setAttribute('role','alert');f.append(error);throw e;}});});}

form('#login-form',async(body,f)=>{try{await api('/api/login',body);f.reset();await initialize();}finally{f.elements.code.value='';}});
form('#bootstrap-form',async(body,f)=>{await api('/api/setup/start',body);f.reset();f.classList.add('hidden');$('#setup-form').classList.remove('hidden');$('#qr').src='/api/setup/qr';});
form('#setup-form',async(body,f)=>{await api('/api/setup/finish',body);f.reset();$('#qr').removeAttribute('src');await initialize();});
form('#user-form',async(body,f)=>{await api('/api/accounts',body);f.reset();$('#user-dialog').close();await loadAll();notice(t('notice_user_created'));});
form('#import-form',async(body,f)=>{await api('/api/accounts/'+importId+'/import',body);f.reset();$('#import-dialog').close();await loadAll();notice(t('notice_token_saved'));});
form('#rename-form',async(body)=>{await api(renamePath,body);$('#rename-dialog').close();await loadAll();notice(t('notice_name_saved'));});
form('#delete-form',async()=>{try{await api('/api/accounts/'+deleteId+'/delete',{});$('#delete-dialog').close();await loadAll();notice(t('notice_user_deleted'));}catch(e){$('#delete-error').textContent=e.message;$('#delete-error').classList.remove('hidden');await loadAll();}});
form('#limit-form',async(body)=>{
  if(!limitTarget)return;
  const f=$('#limit-form');
  if(f.dataset.unlimited==='1'&&body.download_mbps===''&&body.upload_mbps===''){
    await api(limitTarget.path,{unlimited:true});
    $('#limit-dialog').close();await loadAll();
    notice(t('notice_limit_applied'));
    return;
  }
  const dn=body.download_mbps===''?null:Number(body.download_mbps);
  const ul=body.upload_mbps===''?null:Number(body.upload_mbps);
  await api(limitTarget.path,{download_mbps:dn,upload_mbps:ul});
  $('#limit-dialog').close();await loadAll();
  notice(dn===null&&ul===null?t('notice_limit_cleared'):t('notice_limit_applied'));
});

for(const inp of ['#limit-form input[name="download_mbps"]','#limit-form input[name="upload_mbps"]']){
  $(inp).addEventListener('input',()=>{$('#limit-form').dataset.unlimited='';});
}
for(const b of document.querySelectorAll('.preset-btn'))b.addEventListener('click',()=>{
  const v=b.dataset.preset;
  const f=$('#limit-form');
  if(v==='unlimited'){
    f.dataset.unlimited='1';
    f.elements.download_mbps.value='';
    f.elements.upload_mbps.value='';
  }else{
    f.dataset.unlimited='';
    f.elements.download_mbps.value=v;
    f.elements.upload_mbps.value=v;
  }
});
$('#clear-limit-btn').addEventListener('click',()=>perform($('#clear-limit-btn'),async()=>{
  if(!limitTarget)return;
  await api(limitTarget.path,{clear:true});
  $('#limit-dialog').close();await loadAll();notice(t('notice_limit_cleared'));
}));

$('#lang-toggle').addEventListener('click',()=>{
  lang=lang==='ru'?'en':'ru';
  localStorage.setItem('evg_panel_lang',lang);
  applyTranslations();
  if(snapshot){renderUsers();renderNetwork();renderStability();if(auditItemsCache)renderAudit();if(billingModalState&&$('#billing-dialog').open)renderBillingModal();}
});

$('#billing-access-switch').addEventListener('click',()=>perform($('#billing-access-switch'),async()=>{
  if(!billingModalState)return;
  const next=!billingModalState.billing.access_enabled;
  const r=await api('/api/billing/'+billingModalState.accountId+'/access',{enabled:next});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t(next?'notice_access_enabled':'notice_access_disabled'));
}));

for(const tb of document.querySelectorAll('.tariff-btn'))tb.addEventListener('click',()=>perform(tb,async()=>{
  if(!billingModalState)return;
  const r=await api('/api/billing/'+billingModalState.accountId+'/tariff',{tariff:tb.dataset.tariff});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t('notice_tariff_updated'));
}));

$('#billing-start-standard').addEventListener('click',()=>perform($('#billing-start-standard'),async()=>{
  if(!billingModalState)return;
  const r=await api('/api/billing/'+billingModalState.accountId+'/start-standard',{});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t('notice_standard_started'));
}));

$('#billing-mark-paid').addEventListener('click',()=>perform($('#billing-mark-paid'),async()=>{
  if(!billingModalState)return;
  const r=await api('/api/billing/'+billingModalState.accountId+'/mark-paid',{});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t('notice_payment_confirmed'));
}));

$('#cal-prev-month').addEventListener('click',()=>perform($('#cal-prev-month'),async()=>{
  if(!billingModalState)return;
  await loadBillingMonth(billingModalState.accountId,shiftMonth(billingModalState.month,-1));
}));

$('#cal-next-month').addEventListener('click',()=>perform($('#cal-next-month'),async()=>{
  if(!billingModalState)return;
  await loadBillingMonth(billingModalState.accountId,shiftMonth(billingModalState.month,1));
}));

$('#cal-add-day').addEventListener('click',()=>perform($('#cal-add-day'),async()=>{
  if(!billingModalState)return;
  const r=await api('/api/billing/'+billingModalState.accountId+'/calendar/add-days',{days:1});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t('notice_calendar_updated'));
}));

$('#cal-add-month').addEventListener('click',()=>perform($('#cal-add-month'),async()=>{
  if(!billingModalState)return;
  const r=await api('/api/billing/'+billingModalState.accountId+'/calendar/add-month',{});
  billingModalState.billing=r.billing;
  await loadBillingMonth(billingModalState.accountId,billingModalState.month);
  await loadAll();
  notice(t('notice_calendar_updated'));
}));

$('#billing-dialog').addEventListener('close',()=>{billingModalState=null;});

for(const wb of document.querySelectorAll('.win-btn'))wb.addEventListener('click',()=>{
  currentWindow=wb.dataset.window;
  localStorage.setItem('evg_panel_window',currentWindow);
  applyTranslations();
  if(snapshot)loadAll().catch(e=>notice(e.message,true));
  if(view==='stability')loadIncidents().catch(e=>notice(e.message,true));
});

for(const fid of ['#filter-severity','#filter-component','#filter-node'])$(fid).addEventListener('change',()=>{
  if(snapshot)loadIncidents().catch(e=>notice(e.message,true));
});

$('#forget-browser').addEventListener('click',()=>perform($('#forget-browser'),async()=>{await api('/api/browser/forget',{});snapshot=null;$('#accounts').replaceChildren();$('#token-dialog').close();await initialize();notice(t('notice_browser_forgotten'));}));
$('#add-user').addEventListener('click',()=>{$('#user-form').reset();$('#user-dialog').showModal();});
for(const b of document.querySelectorAll('.close-dialog'))b.addEventListener('click',()=>b.closest('dialog').close());
$('#token-dialog').addEventListener('close',()=>{$('#token-value').value='';clearTimeout(clearTokenTimer);});
$('#import-dialog').addEventListener('close',()=>$('#import-form').reset());
$('#copy-token').addEventListener('click',()=>perform($('#copy-token'),async()=>{try{await navigator.clipboard.writeText($('#token-value').value);notice(t('notice_token_copied'));}catch(error){$('#token-value').focus();$('#token-value').select();notice(t('notice_press_ctrl_c'),true);}}));
$('#search').addEventListener('input',renderUsers);
for(const [id,name] of [['users-nav','dashboard'],['network-nav','network'],['stability-nav','stability'],['audit-nav','audit']]){
  $('#'+id).addEventListener('click',()=>perform($('#'+id),async()=>{
    if(!snapshot)return;
    showView(name);
    if(name==='audit')await loadAudit();
    else if(name==='stability')await loadIncidents();
    else await loadAll();
  }));
}
$('#refresh-network').addEventListener('click',()=>perform($('#refresh-network'),loadAll));
$('#refresh-stability').addEventListener('click',()=>perform($('#refresh-stability'),loadIncidents));
$('#logout').addEventListener('click',()=>perform($('#logout'),async()=>{await api('/api/logout',{});snapshot=null;$('#accounts').replaceChildren();$('#token-dialog').close();await initialize();}));
for(const button of document.querySelectorAll('[data-password-target]')){
  const input=document.getElementById(button.dataset.passwordTarget);
  function visibility(shown){
    input.type=shown?'text':'password';button.setAttribute('aria-pressed',String(shown));
    const label=shown?t('hide_pw'):t('show_pw');button.setAttribute('aria-label',label);button.title=label;
  }
  button.addEventListener('click',()=>{
    const start=input.selectionStart,end=input.selectionEnd;
    visibility(input.type==='password');input.focus();
    if(start!==null&&end!==null)input.setSelectionRange(start,end);
  });
  input.form.addEventListener('submit',()=>visibility(false));
  input.form.addEventListener('reset',()=>visibility(false));
}
initialize().catch(e=>notice(e.message,true));
setInterval(()=>{if(snapshot&&!document.hidden)loadAll().catch(e=>notice(e.message,true));},15000);
