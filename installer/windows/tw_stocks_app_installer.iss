;=============================================================================
;  TW Stocks Desktop App tw_stocks_app_installer.iss - Inno Setup installer.
;
;  Purpose
;  -------
;    - Package the desktop application into a Windows installer.
;    - Create a desktop shortcut, Start Menu entry, and uninstall support.
;=============================================================================

#define MyAppName "台股戰士"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Independent side project"
#define MyAppExeName "tw-stocks-app.exe"
#define MyAppSourceExe "..\..\dist\tw-stocks-app.exe"
#define MyAppIcon "..\..\assets\icons\tw-stocks-app.ico"
#define MyOutputDir "..\..\dist\installer"

[Setup]
AppId={{3C1E3D88-9E97-4BE7-A2A2-0A0E3C4D2965}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#MyOutputDir}
OutputBaseFilename=tw-stocks-warrior-setup
SetupIconFile={#MyAppIcon}
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "{#MyAppSourceExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
