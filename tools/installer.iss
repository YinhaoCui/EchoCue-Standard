#ifndef AppVersion
  #error AppVersion is required
#endif
#ifndef ReleaseDir
  #error ReleaseDir is required
#endif
#ifndef Bootstrapper
  #error Bootstrapper is required
#endif
#ifndef ProductName
  #define ProductName "EchoCue"
#endif
#ifndef ProductId
  #define ProductId "5F021B01-4F3C-47A3-BBC8-A0C922C52E45"
#endif
#ifndef PackageName
  #define PackageName "EchoCue"
#endif
#ifndef OutputFolder
  #define OutputFolder "..\dist"
#endif

[Setup]
AppId={#ProductId}
AppName={#ProductName}
AppVersion={#AppVersion}
AppPublisher=EchoCue
AppVerName={#ProductName} {#AppVersion}
DefaultDirName={localappdata}\Programs\{#ProductName}
DefaultGroupName={#ProductName}
; By default Setup skips this page when it finds an earlier installation.
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=..\app\assets\echocue.ico
UninstallDisplayIcon={app}\EchoCue.exe
UninstallDisplayName={#ProductName}
OutputDir={#OutputFolder}
OutputBaseFilename={#PackageName}-{#AppVersion}-Setup-x64
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoVersion={#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#ReleaseDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "installed.flag"; DestDir: "{app}\_internal"; Flags: ignoreversion
Source: "{#Bootstrapper}"; DestDir: "{tmp}"; Flags: dontcopy

[Icons]
Name: "{group}\{#ProductName}"; Filename: "{app}\EchoCue.exe"; WorkingDir: "{app}"; AppUserModelID: "{#PackageName}.Desktop"
Name: "{autodesktop}\{#ProductName}"; Filename: "{app}\EchoCue.exe"; WorkingDir: "{app}"; Tasks: desktopicon; AppUserModelID: "{#PackageName}.Desktop"
Name: "{group}\Uninstall EchoCue"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\EchoCue.exe"; Description: "{cm:LaunchProgram,{#ProductName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#ProductId}_is1';
  ERROR_MORE_DATA = 234;
  RmForceShutdown = 1;

function RmStartSession(var Session: DWORD; Flags: DWORD; Key: String): DWORD;
  external 'RmStartSession@rstrtmgr.dll stdcall';
function RmRegisterResources(Session: DWORD; FileCount: UINT; Files: TArrayOfString;
  AppCount: UINT; Apps: DWORD; ServiceCount: UINT; Services: DWORD): DWORD;
  external 'RmRegisterResources@rstrtmgr.dll stdcall';
function RmGetList(Session: DWORD; var Needed, Count: UINT; Apps: DWORD; var Reasons: DWORD): DWORD;
  external 'RmGetList@rstrtmgr.dll stdcall';
function RmShutdown(Session: DWORD; Flags: DWORD; Status: DWORD): DWORD;
  external 'RmShutdown@rstrtmgr.dll stdcall';
function RmEndSession(Session: DWORD): DWORD;
  external 'RmEndSession@rstrtmgr.dll stdcall';

// EchoCue runs on its bundled Python, so Setup's own list of open programs would call it "Python".
// Ask by name instead, and let Windows close it the way it does at sign-out.
function CloseRunningApp(Folder: String): String;
var
  Session, Reasons: DWORD;
  Needed, Count: UINT;
  Files: TArrayOfString;
begin
  Result := '';
  SetArrayLength(Files, 1);
  Files[0] := AddBackslash(Folder) + '_internal\runtime\python\pythonw.exe';
  if not FileExists(Files[0]) then Exit;
  if RmStartSession(Session, 0, StringOfChar(#0, 33)) <> 0 then Exit;
  try
    Count := 0;
    if RmRegisterResources(Session, 1, Files, 0, 0, 0, 0) <> 0 then Exit;
    if RmGetList(Session, Needed, Count, 0, Reasons) <> ERROR_MORE_DATA then Exit;
    if SuppressibleMsgBox('{#ProductName} is running. Setup will close it and continue.',
        mbInformation, MB_OKCANCEL, IDOK) <> IDOK then
      Result := '{#ProductName} is still running. Close it, then run Setup again.'
    else if RmShutdown(Session, RmForceShutdown, 0) <> 0 then
      Result := '{#ProductName} could not be closed. Quit it from the tray icon, then run Setup again.';
  finally
    RmEndSession(Session);
  end;
end;

// Installing to another folder moves the app: remove the old copy first, because both share
// one uninstall entry and the same shortcuts. Settings and sessions are stored elsewhere.
function RemoveOldCopy(Folder: String): String;
var
  Uninstaller: String;
  ExitCode: Integer;
begin
  Result := '';
  if not RegQueryStringValue(HKCU, UninstallKey, 'UninstallString', Uninstaller) then Exit;
  Uninstaller := RemoveQuotes(Uninstaller);
  if not FileExists(Uninstaller) then Exit;
  if not Exec(Uninstaller, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, ExitCode)
      or (ExitCode <> 0) then
    Result := 'The copy in ' + Folder + ' could not be removed. Uninstall it from Windows Settings, then run Setup again.';
end;

function HasWebView2At(RootKey: Integer): Boolean;
var
  Keys: TArrayOfString;
  I: Integer;
  Name, Version, Key: String;
begin
  Result := False;
  if RegGetSubkeyNames(RootKey, 'Software\Microsoft\EdgeUpdate\Clients', Keys) then
    for I := 0 to GetArrayLength(Keys) - 1 do begin
      Key := 'Software\Microsoft\EdgeUpdate\Clients\' + Keys[I];
      if RegQueryStringValue(RootKey, Key, 'name', Name) and
         RegQueryStringValue(RootKey, Key, 'pv', Version) then
        if (Pos('WebView2', Name) > 0) and (Version <> '') and (Version <> '0.0.0.0') then begin
          Result := True;
          Exit;
        end;
    end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ExitCode: Integer;
  Target, Previous: String;
begin
  Target := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  if not RegQueryStringValue(HKCU, UninstallKey, 'Inno Setup: App Path', Previous) then Previous := Target;
  Previous := RemoveBackslashUnlessRoot(Previous);
  Result := CloseRunningApp(Previous);
  if (Result = '') and (CompareText(Previous, Target) <> 0) then begin
    Result := CloseRunningApp(Target);
    if Result = '' then Result := RemoveOldCopy(Previous);
  end;
  if Result <> '' then Exit;
  if HasWebView2At(HKCU32) or HasWebView2At(HKLM32) then Exit;
  ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
  if not Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install',
      '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
    Result := 'Unable to start Microsoft Edge WebView2 setup. Please install the WebView2 Runtime and retry.'
  else if (ExitCode <> 0) and (ExitCode <> 3010) then
    Result := 'Microsoft Edge WebView2 setup failed. Check your connection, install the WebView2 Runtime, and retry.';
end;
