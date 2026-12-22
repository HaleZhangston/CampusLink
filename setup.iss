[Setup]
#ifdef Trial
AppId=CampusLinkIsolatedTest
DefaultDirName={localappdata}\CampusLinkIsolatedTest
OutputBaseFilename=CampusLink-Test
#else
AppId=CampusLinkPython
DefaultDirName={localappdata}\Programs\CampusLinkPython
OutputBaseFilename=CampusLink-{#Version}-Setup
#endif
AppName=CampusLink
AppVersion={#Version}
VersionInfoVersion={#Version}.0
AppPublisher=CampusLink contributors
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=release
SetupIconFile=app-icon.ico
UninstallDisplayIcon={app}\CampusLink.exe
LicenseFile=LICENSE
Compression=zip/6
AppMutex=Local\CampusLinkPython.Running
CloseApplications=no
WizardStyle=modern
[Languages]
Name: "zh"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
[Files]
Source: "dist\CampusLink\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
#ifndef Trial
[Icons]
Name: "{userprograms}\校园连接"; Filename: "{app}\CampusLink.exe"
Name: "{userdesktop}\校园网自动连接助手"; Filename: "{app}\CampusLink.exe"
[Run]
Filename: "{app}\CampusLink.exe"; Description: "启动校园连接"; Flags: postinstall nowait skipifsilent
[Code]
procedure CurUninstallStepChanged(Step: TUninstallStep);
var Cmd: String;
begin
  if Step = usUninstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'CampusLinkPython', Cmd) then
      if CompareText(Cmd, ExpandConstant('"{app}\CampusLink.exe" --silent')) = 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'CampusLinkPython');
end;
#endif
