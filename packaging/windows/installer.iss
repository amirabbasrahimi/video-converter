#ifndef AppVersion
  #define AppVersion GetEnv("APP_VERSION")
#endif
#if AppVersion == ""
  #define AppVersion "0.5.1"
#endif

#define AppName "VideoConverter"
#define AppPublisher "Amir Abbas Rahimi"
#define AppExeName "VideoConverter.exe"

[Setup]
AppId={{A5A1D4B4-64B0-4DA6-9A64-2E8C4B07F021}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\..\dist-installer
OutputBaseFilename=VideoConverter-Setup-{#AppVersion}
SetupIconFile=..\..\assets\app.ico
UninstallDisplayIcon={app}\{#AppExeName}
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "..\..\dist\VideoConverter\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\docs\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\VideoConverter"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\VideoConverter"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch VideoConverter"; Flags: postinstall nowait skipifsilent
