; Inno Setup script for the Mathix installer. build.ps1 passes the version:
;   ISCC /DMathixVersion=0.1.2 mathix.iss
; It installs for the current user only (no administrator rights needed), so it also
; works on a work computer. The notes are never touched by installing or uninstalling.
#ifndef MathixVersion
  #define MathixVersion "0.0.0"
#endif

[Setup]
; Fixed identifier: it is how a newer installer finds and replaces an older Mathix.
AppId={{6F1D3C52-8B7A-4E0B-9C47-2A5D1E8F3B69}
AppName=Mathix
AppVersion={#MathixVersion}
AppPublisher=Adam Jeiel
AppPublisherURL=https://github.com/adamjeiel/mathix
AppSupportURL=https://github.com/adamjeiel/mathix/issues
DefaultDirName={autopf}\Mathix
DefaultGroupName=Mathix
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\..\LICENSE
SetupIconFile=mathix.ico
UninstallDisplayIcon={app}\mathix.exe
OutputDir=..\..\dist
OutputBaseFilename=Mathix-{#MathixVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\build\windows\dist\Mathix\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Mathix"; Filename: "{app}\mathix.exe"
Name: "{autodesktop}\Mathix"; Filename: "{app}\mathix.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\mathix.exe"; Description: "{cm:LaunchProgram,Mathix}"; Flags: nowait postinstall skipifsilent
