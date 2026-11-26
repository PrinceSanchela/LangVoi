; =====================================================================
; LangVoi Voice Studio (Online Edition) - Inno Setup 7 Script
; Lead Architect & Publisher: Prince Sanchela
; Email: contact.princesanchela@gmail.com
; =====================================================================

#define MyAppName "LangVoi Voice Studio (Online Edition)"
#define MyAppShortName "LangVoi Online"
#define MyAppVersion "2.3.0.0"
#define MyAppPublisher "Prince Sanchela"
#define MyAppCopyright "Copyright (C) 2026 Prince Sanchela. All Rights Reserved."
#define MyAppURL "https://github.com/PrinceSanchela/LangVoi"
#define MyAppExeName "LangVoi_Studio.exe"
#define MyAppId "{8B2F3A19-6C4D-4A58-B92F-173699D8E092}"

[Setup]
AppId={{8B2F3A19-6C4D-4A58-B92F-173699D8E092}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright={#MyAppCopyright}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Multi-Step Wizard Configuration with Custom Folder & Software Name Support
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=no
DefaultDirName={autopf}\LangVoi Voice Studio (Online Edition)
DefaultGroupName=LangVoi Voice Studio (Online Edition)
LicenseFile=LICENSE
AppendDefaultDirName=yes
DirExistsWarning=auto
AlwaysShowDirOnReadyPage=yes
AlwaysShowGroupOnReadyPage=yes

; Flexible Privileges (works with or without elevation)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline dialog

; Output Configuration
OutputDir=release\unsigned_software
OutputBaseFilename=LangVoi_Online_Setup
SetupIconFile=assets\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

; Modern Visual Styling
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=120,120
WizardImageFile=assets\wizard_banner.png
WizardSmallImageFile=assets\wizard_small.png
ArchitecturesInstallIn64BitMode=x64compatible

; Comprehensive Windows Version Information & Metadata
VersionInfoVersion=2.3.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Setup
VersionInfoTextVersion={#MyAppVersion}
VersionInfoCopyright={#MyAppCopyright}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion=2.3.0.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "LangVoi_Studio.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "run.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "main.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "app\*"; DestDir: "{app}\app"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "core\*"; DestDir: "{app}\core"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "config\*"; DestDir: "{app}\config"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "samples\*"; DestDir: "{app}\samples"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\app_icon.ico"; WorkingDir: "{app}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\app_icon.ico"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent unchecked
