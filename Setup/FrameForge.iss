#define AppVersion "2.3.0"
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

ShowLanguageDialog=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "..\studio.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\motors.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\language.py"; DestDir: "{app}"; Flags: ignoreversion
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
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\app.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,FrameForge Studio}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\language.txt"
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

function LocalText(SpanishText, EnglishText: String): String;
begin
  if ActiveLanguage = 'english' then Result := EnglishText else Result := SpanishText;
end;

procedure InitializeWizard;
var
  Previous: String;
begin
  MotorPage := CreateInputOptionPage(wpSelectDir, LocalText('Motor de procesamiento', 'Processing engine'),
    LocalText('Elige cómo procesar los videos', 'Choose how to process videos'),
    LocalText('La elección se puede cambiar desde FrameForge. La instalación descarga los componentes necesarios. CPU es compatible con Intel y AMD sin CUDA.', 'You can change this later. Setup will download the required components. CPU supports Intel and AMD without CUDA.'),
    True, False);
  MotorPage.Add(LocalText('CPU + SAM 2 — IA para cualquier objeto, sin CUDA', 'CPU + SAM 2 — AI without CUDA'));
  MotorPage.Add(LocalText('NVIDIA + SAM 2 — GPU compatible; también admite CPU', 'NVIDIA + SAM 2 — compatible GPU and CPU'));
  MotorPage.Add(LocalText('Ligero (Color) — puntos, trazos y movimiento sin CUDA', 'Light (Color) — points, strokes and motion without CUDA'));
  MotorPage.SelectedValueIndex := 0;
  Previous := GetPreviousData('Motor', 'CPU');
  if Previous = 'GPU' then MotorPage.SelectedValueIndex := 1;
  if Previous = 'Color' then MotorPage.SelectedValueIndex := 2;
  InstallProgress := CreateOutputProgressPage(LocalText('Preparando componentes', 'Preparing components'), LocalText('Python, FFmpeg y el motor seleccionado', 'Python, FFmpeg and the selected engine'));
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
      '" -Mode ' + Motor + ' -Language ' + ActiveLanguage + ' -ManagedBySetup -TargetDir "' + ExpandConstant('{app}') + '"';
    InstallProgress.SetText(LocalText('Instalando el motor ', 'Installing engine ') + Motor + '…', LocalText('Puede tardar varios minutos. Consulta los mensajes de la consola.', 'This may take several minutes. See console for details.'));
    InstallProgress.Show;
    try
      if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
         CommandLine, ExpandConstant('{app}'), SW_SHOW, ewWaitUntilTerminated, Code) then
        RaiseException(LocalText('No pudo iniciarse el instalador de dependencias.', 'Could not start dependency setup.'));
      if Code <> 0 then
        RaiseException(LocalText('No se completó la instalación de dependencias. Ejecuta Setup de nuevo.', 'Dependency setup failed. Run Setup again.'));
    finally
      InstallProgress.Hide;
    end;
  end;
end;
