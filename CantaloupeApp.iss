#define MyAppName "Cantaloupe App"
#define MyAppVersion "3.0.0"
#define MyAppPublisher "Cantaloupe"
#define MyAppExeName "CantaloupeApp.exe"

[Setup]
AppId={{C4A7B6D2-5E91-4A21-9D3C-7F0A6E2B3C41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Cantaloupe App
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=release
OutputBaseFilename=Cantaloupe_Setup
SetupIconFile=assets\cantaloupe.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=no
RestartApplications=no
ShowLanguageDialog=no
LanguageDetectionMethod=none

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng Cantaloupe App trên Desktop"; GroupDescription: "Lối tắt:"; Flags: checkedonce
Name: "startup"; Description: "Khởi động Cantaloupe App cùng Windows"; GroupDescription: "Tùy chọn:"; Flags: unchecked

[Files]
Source: "dist\CantaloupeApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Cantaloupe App"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Cantaloupe App"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "CantaloupeApp"; ValueData: """{app}\{#MyAppExeName}"" --autostart"; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Khởi chạy Cantaloupe App"; Flags: postinstall nowait skipifsilent

[Code]
procedure KillCantaloupe();
var ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin KillCantaloupe(); Result := ''; end;
function InitializeUninstall(): Boolean;
begin KillCantaloupe(); Result := True; end;
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { Dữ liệu người dùng vẫn nằm trong %APPDATA%\MochiDesktop để bảo toàn dữ liệu cũ }
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'CantaloupeApp');
end;
