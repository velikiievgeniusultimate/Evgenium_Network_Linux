#ifndef AppVersion
 #error AppVersion required
#endif
#ifndef PackageDir
 #error PackageDir required
#endif
#ifndef OutputDir
 #error OutputDir required
#endif
[Setup]
AppId={{53E2495A-A134-40DC-BA91-D2FD582DE3AD}
AppName=EvgeniumVPN
AppVersion={#AppVersion}
AppPublisher=EvgeniumVPN
AppPublisherURL=https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux
DefaultDirName={autopf}\EvgeniumNetwork
UsePreviousAppDir=no
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
SetupIconFile=Assets\Evgenium.ico
UninstallDisplayIcon={app}\Evgenium.exe
UninstallDisplayName=EvgeniumVPN
OutputDir={#OutputDir}
OutputBaseFilename=Evgenium-Windows-{#AppVersion}-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupMutex=Global\EvgeniumNetwork.Setup
CloseApplications=no
RestartApplications=no
[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Files]
Source: "{#PackageDir}\port-runtime\*"; DestDir: "{app}\port-runtime"; Flags: ignoreversion recursesubdirs
Source: "{#PackageDir}\live_support.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\public_port.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\zapret_cleanup.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\flowseal-catalog.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\Evgenium.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\Evgenium.exe.config"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\EvgeniumEngine.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\xray.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\wintun.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\VERSION"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\README.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\LICENSE-*"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{commonprograms}\EvgeniumVPN"; Filename: "{app}\Evgenium.exe"; IconFilename: "{app}\Evgenium.exe"; IconIndex: 0
Name: "{commondesktop}\EvgeniumVPN"; Filename: "{app}\Evgenium.exe"; IconFilename: "{app}\Evgenium.exe"; IconIndex: 0
[Run]
Filename: "{app}\EvgeniumEngine.exe"; Parameters: "upgrade-start"; Flags: runhidden waituntilterminated
Filename: "{app}\Evgenium.exe"; Description: "Запустить EvgeniumVPN"; Flags: nowait postinstall skipifsilent runasoriginaluser; Check: LaunchFresh
Filename: "{app}\Evgenium.exe"; Flags: nowait skipifnotsilent runasoriginaluser; Check: LaunchFresh
Filename: "{app}\Evgenium.exe"; Flags: nowait runasoriginaluser; Check: RestartAfterUpgrade
[Code]
var StoppedForUpgrade, Completed, Upgrading: Boolean;
function ShouldLaunch: Boolean;
var I: Integer;
begin
 Result := True;
 for I := 1 to ParamCount do if CompareText(ParamStr(I), '/NOLAUNCH') = 0 then Result := False;
end;
function LaunchFresh: Boolean;
begin
 Result := not Upgrading and ShouldLaunch;
end;
function RestartAfterUpgrade: Boolean;
begin
 Result := Upgrading and ShouldLaunch;
end;
procedure SplitSemVer(Value: String; var Core, Pre: String);
var P: Integer;
begin
 P := Pos('-', Value);
 if P = 0 then begin Core := Value; Pre := ''; end
 else begin Core := Copy(Value, 1, P - 1); Pre := Copy(Value, P + 1, Length(Value) - P); end;
end;
function NextDotToken(var Value: String): String;
var P: Integer;
begin
 P := Pos('.', Value);
 if P = 0 then begin Result := Value; Value := ''; end
 else begin Result := Copy(Value, 1, P - 1); Delete(Value, 1, P); end;
end;
function IsAsciiDigits(Value: String): Boolean;
var I: Integer;
begin
 Result := Length(Value) > 0;
 for I := 1 to Length(Value) do
  if (Value[I] < '0') or (Value[I] > '9') then begin Result := False; Exit; end;
end;
function StripLeadingZeros(Value: String): String;
begin
 while (Length(Value) > 1) and (Value[1] = '0') do Delete(Value, 1, 1);
 Result := Value;
end;
function CompareOrdinalString(A, B: String): Integer;
var I, MinLen: Integer;
begin
 MinLen := Length(A);
 if Length(B) < MinLen then MinLen := Length(B);
 for I := 1 to MinLen do begin
  if Ord(A[I]) > Ord(B[I]) then begin Result := 1; Exit; end;
  if Ord(A[I]) < Ord(B[I]) then begin Result := -1; Exit; end;
 end;
 if Length(A) > Length(B) then Result := 1
 else if Length(A) < Length(B) then Result := -1
 else Result := 0;
end;
function CompareVersion(A,B: String): Integer;
var
 CoreA, CoreB, PreA, PreB, TokA, TokB: String;
 I, X, Y: Integer;
 NumA, NumB: Boolean;
begin
 SplitSemVer(A, CoreA, PreA);
 SplitSemVer(B, CoreB, PreB);
 Result := 0;
 for I := 1 to 3 do begin
  X := StrToIntDef(NextDotToken(CoreA), 0);
  Y := StrToIntDef(NextDotToken(CoreB), 0);
  if X > Y then begin Result := 1; Exit; end;
  if X < Y then begin Result := -1; Exit; end;
 end;
 if (PreA = '') and (PreB = '') then begin Result := 0; Exit; end;
 if PreA = '' then begin Result := 1; Exit; end;
 if PreB = '' then begin Result := -1; Exit; end;
 while (PreA <> '') or (PreB <> '') do begin
  if PreA = '' then begin Result := -1; Exit; end;
  if PreB = '' then begin Result := 1; Exit; end;
  TokA := NextDotToken(PreA);
  TokB := NextDotToken(PreB);
  if TokA <> TokB then begin
   NumA := IsAsciiDigits(TokA);
   NumB := IsAsciiDigits(TokB);
   if NumA and NumB then begin
    TokA := StripLeadingZeros(TokA);
    TokB := StripLeadingZeros(TokB);
    if Length(TokA) > Length(TokB) then begin Result := 1; Exit; end;
    if Length(TokA) < Length(TokB) then begin Result := -1; Exit; end;
    Result := CompareOrdinalString(TokA, TokB);
    if Result <> 0 then Exit;
   end else if NumA then begin
    Result := -1; Exit;
   end else if NumB then begin
    Result := 1; Exit;
   end else begin
    Result := CompareOrdinalString(TokA, TokB);
    if Result <> 0 then Exit;
   end;
  end;
 end;
end;
function InitializeSetup: Boolean;
var Existing: String;
begin
 Result:=True;
 Upgrading:=RegQueryStringValue(HKLM,'Software\Microsoft\Windows\CurrentVersion\Uninstall\{53E2495A-A134-40DC-BA91-D2FD582DE3AD}_is1','DisplayVersion',Existing);
 if Upgrading then
  if CompareVersion(Existing,'{#AppVersion}')>0 then begin SuppressibleMsgBox('Уже установлена более новая версия EvgeniumVPN. Понижение версии отменено.',mbError,MB_OK,IDOK);Result:=False;end;
end;
function CloseDesktop: Boolean;
var Code,I: Integer;
begin
 Result:=True;
 if FileExists(ExpandConstant('{app}\Evgenium.exe')) then begin
  Exec(ExpandConstant('{app}\Evgenium.exe'),'--command close-gui','',SW_HIDE,ewWaitUntilTerminated,Code);
  for I:=1 to 150 do begin if not CheckForMutexes('Local\EvgeniumNetwork.Desktop') then Exit;Sleep(100);end;
  Result:=False;
 end;
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Code: Integer;
begin
 Result:='';
 if CompareText(ExpandConstant('{app}'),ExpandConstant('{autopf}\EvgeniumNetwork'))<>0 then begin Result:='Приложение должно устанавливаться в защищённую системную папку.';Exit;end;
 if not CloseDesktop then begin Result:='Дождитесь завершения диагностики и закройте EvgeniumVPN.';Exit;end;
 if FileExists(ExpandConstant('{app}\EvgeniumEngine.exe')) then begin
  if not Exec(ExpandConstant('{app}\EvgeniumEngine.exe'),'upgrade-stop','',SW_HIDE,ewWaitUntilTerminated,Code) then begin Result:='Не удалось подготовить сетевую службу к обновлению.';Exit;end;
  if Code<>0 then begin Result:='Не удалось остановить свою сетевую службу. Настройки сохранены.';Exit;end;
  StoppedForUpgrade:=True;
 end;
end;
procedure CurStepChanged(CurStep: TSetupStep);
var
 Code: Integer;
 LegacyShortcut: String;
begin
 if CurStep=ssPostInstall then begin
  LegacyShortcut:='Evgenium'+' Network.lnk';
  DeleteFile(ExpandConstant('{commonprograms}\')+LegacyShortcut);
  DeleteFile(ExpandConstant('{commondesktop}\')+LegacyShortcut);
  if not Exec(ExpandConstant('{app}\Evgenium.exe'),'--command prepare','',SW_HIDE,ewWaitUntilTerminated,Code) then RaiseException('Не удалось запустить подготовку компонентов VPN.');
  if Code<>0 then RaiseException('Не удалось подготовить компоненты VPN. Повторите установку с правами администратора.');
 end;
 if CurStep=ssDone then Completed:=True;
end;
procedure DeinitializeSetup;
var Code: Integer;
begin
 if StoppedForUpgrade and not Completed then Exec(ExpandConstant('{app}\EvgeniumEngine.exe'),'upgrade-start','',SW_HIDE,ewWaitUntilTerminated,Code);
end;
function InitializeUninstall: Boolean;
var Code: Integer;
begin
 Result:=False;
 if not CloseDesktop then begin SuppressibleMsgBox('Дождитесь завершения диагностики и повторите удаление.',mbError,MB_OK,IDOK);Exit;end;
 if not FileExists(ExpandConstant('{app}\Evgenium.exe')) then begin SuppressibleMsgBox('Повторно запустите установщик для восстановления файлов, затем удалите приложение.',mbError,MB_OK,IDOK);Exit;end;
 if not Exec(ExpandConstant('{app}\Evgenium.exe'),'--command uninstall','',SW_HIDE,ewWaitUntilTerminated,Code) then Exit;
 if Code<>0 then begin SuppressibleMsgBox('Не удалось удалить туннель или ключи. Приложение сохранено. Повторите удаление.',mbError,MB_OK,IDOK);Exit;end;
 Result:=True;
end;
