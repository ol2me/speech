#ifndef AppVersion
  #define AppVersion "0.4.3-beta"
#endif
[Setup]
AppId={{B30B3A29-8D85-4C74-B075-7B260B93DB84}
AppName=Speech
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Speech
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\installer-dist
OutputBaseFilename=Speech-{#AppVersion}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Speech
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
[Files]
Source: "..\installer-stage\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
[Icons]
Name: "{userprograms}\Speech"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\installer\windows_launcher.py"""; WorkingDir: "{app}"; IconFilename: "{app}\public\speech.ico"; AppUserModelID: "Ol2Me.Speech"
Name: "{userdesktop}\Speech"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\installer\windows_launcher.py"""; WorkingDir: "{app}"; IconFilename: "{app}\public\speech.ico"; AppUserModelID: "Ol2Me.Speech"; Tasks: desktopicon
[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\installer\windows_launcher.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Speech}"; Flags: nowait postinstall skipifsilent
