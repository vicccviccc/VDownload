#define AppName "VDownload"
#define AppVersion "2.2"
[Setup]
AppId=VDownload.vicccviccc
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=VDownload
AppPublisherURL=https://github.com/vicccviccc/VDownload
DefaultDirName={localappdata}\Programs\VDownload
DefaultGroupName=VDownload
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\VDownload.exe
SetupIconFile=..\build\vdownload.ico
OutputDir=..\build\installer
OutputBaseFilename=VDownload-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; Flags: unchecked

[Files]
Source: "..\dist\VDownload\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\VDownload"; Filename: "{app}\VDownload.exe"
Name: "{autodesktop}\VDownload"; Filename: "{app}\VDownload.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VDownload.exe"; Description: "Abrir VDownload"; Flags: nowait postinstall skipifsilent
