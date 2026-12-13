[Setup]
AppId=AlphaForge.Blindboy007
AppName=AlphaForge
AppVersion=0.39.0
AppPublisher=Blindboy007
DefaultDirName={localappdata}\Programs\AlphaForge
DefaultGroupName=AlphaForge
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=AlphaForge_0.39.0_Windows_x64_Setup
SetupIconFile=..\alphaforge\assets\icon.ico
UninstallDisplayIcon={app}\AlphaForge.exe
Compression=lzma2
SolidCompression=yes
[Files]
Source: "..\dist\AlphaForge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\AlphaForge"; Filename: "{app}\AlphaForge.exe"
[Run]
Filename: "{app}\AlphaForge.exe"; Description: "Launch AlphaForge"; Flags: nowait postinstall skipifsilent
