[Setup]
AppId={{95D5BFC2-E282-4E91-92E9-7BF7319C470B}
AppName=PIMS
AppVersion=1.3.0.5
AppVerName=PIMS 1.3.0 B5
DefaultDirName={localappdata}\Programs\PIMS
DisableDirPage=yes
UsePreviousAppDir=no
DefaultGroupName=PIMS
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=output
OutputBaseFilename=PIMS_Setup
SetupIconFile=assets\pims.ico
UninstallDisplayIcon={app}\PIMS.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=payload\Installation terms.txt
CloseApplications=yes
RestartApplications=no
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "payload\PIMS.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\Installation notes.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\Installation terms.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\DISCLAIMER.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\ThirdPartyNotices\*"; DestDir: "{app}\ThirdPartyNotices"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\PIMS\PIMS"; Filename: "{app}\PIMS.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\PIMS"; Filename: "{app}\PIMS.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Code]
function InitializeSetup(): Boolean;
begin
  Result := not WizardSilent;
  if not Result then
    Log('Silent installation is disabled: interactive license acceptance is required.');
end;
