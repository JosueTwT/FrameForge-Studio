#define AppVersion "2.2.0"
[Setup]
AppId=FrameForgeStudio.JosueTwT
AppName=FrameForge Studio
AppVersion={#AppVersion}
AppPublisher=JosueTwT
AppPublisherURL=https://github.com/JosueTwT/FrameForge-Studio
AppUpdatesURL=https://github.com/JosueTwT/FrameForge-Studio/releases
DefaultDirName={localappdata}\Programs\FrameForge
DefaultGroupName=FrameForge Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=FrameForge-Studio-{#AppVersion}-Setup
SetupIconFile=..\FrameForge.ico
UninstallDisplayIcon={app}\FrameForge.ico
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; Flags: unchecked

[Files]
Source: "..\studio.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\motors.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\title.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\NOTES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\app.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\engine.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\updater.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\updates.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\FrameForge.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LEEME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Instalador\install.ps1"; DestDir: "{app}\Instalador"; Flags: ignoreversion
Source: "..\Instalador\install-core.ps1"; DestDir: "{app}\Instalador"; Flags: ignoreversion

[Icons]
Name: "{group}\FrameForge Studio"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\app.py"""; WorkingDir: "{app}"; AppUserModelID: "JosueTwT.FrameForge.Studio"; IconFilename: "{app}\FrameForge.ico"
Name: "{autodesktop}\FrameForge Studio"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\app.py"""; WorkingDir: "{app}"; AppUserModelID: "JosueTwT.FrameForge.Studio"; IconFilename: "{app}\FrameForge.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\app.py"""; WorkingDir: "{app}"; Description: "Abrir FrameForge Studio"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files; Name: "{app}\install-profile.json"

[Code]
var
  MotorPage: TInputOptionWizardPage;
  Motor: String;
  Code: Integer;
  CommandLine: String;
  InstallProgress: TOutputProgressWizardPage;

procedure InitializeWizard;
var
  Previous: String;
begin
  MotorPage := CreateInputOptionPage(wpSelectDir, 'Motor de procesamiento',
    'Elige cómo procesar los videos',
    'La elección se puede cambiar desde FrameForge. La instalación descarga los componentes necesarios. CPU es compatible con Intel y AMD sin CUDA.',
    True, False);
  MotorPage.Add('CPU + SAM 2 — IA para cualquier objeto, sin CUDA');
  MotorPage.Add('NVIDIA + SAM 2 — GPU compatible; también admite CPU');
  MotorPage.Add('Ligero (Color) — puntos, trazos y movimiento sin CUDA');
  MotorPage.SelectedValueIndex := 0;
  Previous := GetPreviousData('Motor', 'CPU');
  if Previous = 'GPU' then MotorPage.SelectedValueIndex := 1;
  if Previous = 'Color' then MotorPage.SelectedValueIndex := 2;
  InstallProgress := CreateOutputProgressPage('Preparando componentes', 'Python, FFmpeg y el motor seleccionado');
end;

function SelectedMotor: String;
begin
  Result := 'CPU';
  if MotorPage.SelectedValueIndex = 1 then Result := 'GPU';
  if MotorPage.SelectedValueIndex = 2 then Result := 'Color';
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  SetPreviousData(PreviousDataKey, 'Motor', SelectedMotor);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    Motor := SelectedMotor;
    CommandLine := '-NoProfile -ExecutionPolicy Bypass -File "' +
      ExpandConstant('{app}\Instalador\install-core.ps1') +
      '" -Mode ' + Motor + ' -ManagedBySetup -TargetDir "' + ExpandConstant('{app}') + '"';
    InstallProgress.SetText('Instalando el motor ' + Motor + '…', 'Puede tardar varios minutos. Consulta los mensajes de la consola.');
    InstallProgress.Show;
    try
      if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
         CommandLine, ExpandConstant('{app}'), SW_SHOW, ewWaitUntilTerminated, Code) then
        RaiseException('No pudo iniciarse el instalador de dependencias.');
      if Code <> 0 then
        RaiseException('No se completó la instalación de dependencias. Ejecuta Setup de nuevo.');
    finally
      InstallProgress.Hide;
    end;
  end;
end;
