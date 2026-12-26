; StkComp. Copyright (C) 2026 Edoardo Gardelli. SPDX-License-Identifier: GPL-3.0-only
; Uso: iscc /DVersione=7.0 /DSorgente=C:\...\build distribuzione\StkComp.iss
[Setup]
AppId=StkComp
AppName=StkComp
AppVersion={#Versione}
AppVerName=StkComp {#Versione}
AppPublisher=Edoardo Gardelli
VersionInfoVersion={#Versione}
DefaultDirName={localappdata}\Programs\StkComp
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=StkComp-Setup
SetupIconFile={#Sorgente}\icona.ico
UninstallDisplayIcon={app}\icona.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
it.Aperto=StkComp è aperto. Chiudilo e riprova.
en.Aperto=StkComp is open. Close it and try again.
es.Aperto=StkComp está abierto. Ciérralo e inténtalo de nuevo.
fr.Aperto=StkComp est ouvert. Fermez-le et réessayez.
de.Aperto=StkComp ist geöffnet. Schließen Sie es und versuchen Sie es erneut.

[InstallDelete]
; librerie della versione precedente, comprese quelle installate con il vecchio "Installa StkComp.bat"
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\ambiente"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files; Name: "{app}\disinstalla.py"
Type: files; Name: "{app}\collegamenti.json"

[Files]
Source: "{#Sorgente}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\StkComp"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s -E ""{app}\desktop.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icona.ico"; AppUserModelID: "Edo.StkComp"
Name: "{userdesktop}\StkComp"; Filename: "{app}\python\pythonw.exe"; Parameters: "-s -E ""{app}\desktop.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icona.ico"; AppUserModelID: "Edo.StkComp"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\StkComp"; Flags: deletekey dontcreatekey

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-s -E ""{app}\desktop.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,StkComp}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\python\pythonw.exe"; Parameters: "-s -E ""{app}\desktop.py"""; WorkingDir: "{app}"; Flags: nowait; Check: Aggiornamento

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
Type: filesandordirs; Name: "{localappdata}\StkComp"

[Code]
const Mutex = 'StkComp.TitoliAConfronto';

function Aggiornamento: Boolean;
begin
  Result := ExpandConstant('{param:AGGIORNA|0}') = '1';
end;

{ StkComp si chiude da solo quando si aggiorna: si aspetta fino a 30 secondi. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var I: Integer;
begin
  Result := '';
  if WizardSilent then
    for I := 1 to 60 do
      if CheckForMutexes(Mutex) then Sleep(500) else Break;
  if CheckForMutexes(Mutex) then
    Result := CustomMessage('Aperto')
  else
    Sleep(1000);
end;

function InitializeUninstall: Boolean;
begin
  Result := not CheckForMutexes(Mutex);
  if not Result then
    SuppressibleMsgBox(CustomMessage('Aperto'), mbError, MB_OK, IDOK);
end;
