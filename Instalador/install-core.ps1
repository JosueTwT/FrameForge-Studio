param([string]$SourcePath,[string]$TargetDir,[ValidateSet('CPU','GPU','Color','Update')][string]$Mode='CPU')
$ErrorActionPreference='Stop'
function Say($s){ Write-Host "[FrameForge] $s" }
function Find-Python {
  $py = Get-Command py.exe -ErrorAction SilentlyContinue
  if ($py) { & py -3.11 -c "import sys; print(sys.executable)" 2>$null | Select-Object -Last 1 }
}
function Install-Python {
  Say 'Descargando Python 3.11…'
  $installer = Join-Path $env:TEMP 'FrameForge-Python311.exe'
  Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile $installer
  $dest = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311'
  $p = Start-Process $installer -ArgumentList @('/quiet','InstallAllUsers=0','PrependPath=0','Include_launcher=1','Include_pip=1',"TargetDir=`"$dest`"") -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw 'No se pudo instalar Python 3.11.' }
  $env:Path = "$dest;$dest\Scripts;$env:Path"
  return (Join-Path $dest 'python.exe')
}
$SourcePath = (Resolve-Path $SourcePath).Path
$TargetDir = [IO.Path]::GetFullPath($TargetDir)
Say "Instalando archivos en $TargetDir"
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
# Preserve the existing virtual environment during updates.
Get-ChildItem -LiteralPath $SourcePath -Force | Where-Object { $_.Name -ne '.venv' -and $_.Name -ne '__pycache__' } | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination $TargetDir -Recurse -Force
}
$venv = Join-Path $TargetDir '.venv'
if ($Mode -ne 'Update' -or -not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
  $python = Find-Python
  if (-not $python) { $python = Install-Python }
  if (-not $python) { throw 'Python 3.11 no quedó disponible. Reinicia Windows e intenta otra vez.' }
  Say 'Creando entorno privado de FrameForge…'
  & $python -m venv $venv
  if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual.' }
  $vp = Join-Path $venv 'Scripts\python.exe'
  Say 'Instalando componentes de imagen y video…'
  & $vp -m pip install --upgrade pip setuptools wheel
  if ($LASTEXITCODE -ne 0) { throw 'Falló la actualización de pip.' }
  & $vp -m pip install 'numpy==1.26.4' 'Pillow>=10.4,<13' 'imageio-ffmpeg>=0.5,<1'
  if ($LASTEXITCODE -ne 0) { throw 'Falló la instalación de las dependencias básicas.' }
  if ($Mode -eq 'CPU' -or $Mode -eq 'GPU') {
    Say 'Instalando PyTorch…'
    if ($Mode -eq 'GPU') { & $vp -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128 }
    else { & $vp -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu }
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar PyTorch.' }
    Say 'Instalando SAM 2…'
    $env:SAM2_BUILD_CUDA='0'
    & $vp -m pip install --no-build-isolation 'https://github.com/facebookresearch/sam2/archive/refs/heads/main.zip'
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar SAM 2. Puedes volver a ejecutar el instalador en modo Color.' }
  }
}
# Create a no-console launcher and Start Menu/Desktop shortcuts.
$pythonw = Join-Path $venv 'Scripts\pythonw.exe'
$launcher = Join-Path $TargetDir 'FrameForge.vbs'
@"
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "$TargetDir"
sh.Run Chr(34) & "$pythonw" & Chr(34) & " " & Chr(34) & "$TargetDir\app.py" & Chr(34), 0, False
"@ | Set-Content -LiteralPath $launcher -Encoding ASCII
$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$start = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\FrameForge Studio'
New-Item -ItemType Directory -Force -Path $start | Out-Null
foreach ($lnk in @((Join-Path $desktop 'FrameForge Studio.lnk'),(Join-Path $start 'FrameForge Studio.lnk'))) {
  $sc = $ws.CreateShortcut($lnk); $sc.TargetPath = "$env:WINDIR\System32\wscript.exe"; $sc.Arguments = "`"$launcher`""; $sc.WorkingDirectory = $TargetDir; $sc.Description = 'FrameForge Studio - video a transparencia'; $sc.IconLocation = (Join-Path $TargetDir 'FrameForge.ico'); $sc.Save()
}
$uninstall = Join-Path $TargetDir 'Desinstalar.bat'
@"
@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Instalador\uninstall.ps1" -TargetDir "%~dp0"
"@ | Set-Content -LiteralPath $uninstall -Encoding ASCII
Say 'Instalación finalizada. Abre FrameForge Studio desde el escritorio.'
exit 0
