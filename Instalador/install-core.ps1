param(
  [string]$SourcePath = "",
  [string]$TargetDir = "$env:LOCALAPPDATA\Programs\FrameForge",
  [ValidateSet('CPU','GPU','Color','Update')][string]$Mode='CPU',
  [string]$Language='',
  [switch]$ManagedBySetup
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Say($s){ Write-Host "[FrameForge] $s" }
if (!$SourcePath) { $SourcePath = Split-Path -Parent $PSScriptRoot }
$SourcePath = (Resolve-Path -LiteralPath ($SourcePath.Trim('"'))).Path.TrimEnd('\')
$TargetDir = [IO.Path]::GetFullPath($TargetDir.Trim('"')).TrimEnd('\')
if ($TargetDir.Length -lt 4 -or $TargetDir -eq $env:USERPROFILE -or $TargetDir -eq $env:LOCALAPPDATA -or $TargetDir -eq $env:WINDIR) { throw 'Selecciona una carpeta dedicada a FrameForge.' }
$profile = Join-Path $TargetDir 'install-profile.json'
if ($Mode -eq 'Update') {
  $existing=Join-Path $TargetDir '.venv\Scripts\python.exe'
  if (!(Test-Path -LiteralPath $existing)) {throw 'No se encontró Python. Usa el instalador completo.'}
  & $existing -m pip install --disable-pip-version-check 'PySide6-Essentials==6.8.3' 'scipy==1.13.1' 'opencv-python-headless==4.11.0.86' 'psutil>=5.9,<8' 'numpy==1.26.4'
  if ($LASTEXITCODE -ne 0) {throw 'No se pudo instalar Qt. Revisa la conexión.'}
  & $existing -c "from PySide6 import QtWidgets,QtGui,QtCore"
  if ($LASTEXITCODE -ne 0) {throw 'No se pudo cargar Qt.'}
}
if ($SourcePath -ne $TargetDir) {
  if ((Test-Path -LiteralPath $TargetDir) -and !(Test-Path -LiteralPath (Join-Path $TargetDir 'app.py')) -and @(Get-ChildItem -LiteralPath $TargetDir -Force).Count -gt 0) { throw 'Selecciona una carpeta vacía o una instalación existente de FrameForge.' }
  New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
  foreach ($name in @('language.py','motors.py','studio.py','title.json','NOTES.txt','app.py','engine.py','updater.py','updates.json','FrameForge.ico','LEEME.txt','Instalar.bat','Iniciar.bat','Instalador')) {
    $item=Join-Path $SourcePath $name
    if (Test-Path -LiteralPath $item) { Copy-Item -LiteralPath $item -Destination $TargetDir -Recurse -Force }
  }
}
$venv = Join-Path $TargetDir '.venv'
$vp = Join-Path $venv 'Scripts\python.exe'
$oldMode = ''
if (Test-Path -LiteralPath $profile) { try { $oldMode=(Get-Content -LiteralPath $profile -Raw | ConvertFrom-Json).mode } catch {} }
if ($Mode -eq 'Update') {
  if (Test-Path -LiteralPath $vp) { Say 'Conservando el entorno y el motor instalado.' }
  else { $Mode='CPU' }
}
function Find-Python {
  $local=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
  if (Test-Path -LiteralPath $local) { return $local }
  if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    try {
      $result = & py -3.11 -c "import sys; print(sys.executable if sys.maxsize > 2**32 else '')" 2>$null
      if ($LASTEXITCODE -eq 0 -and $result) { return ($result | Select-Object -Last 1) }
    } catch {}
  }
}
function Install-Python {
  Say 'Descargando Python 3.11 desde python.org...'
  $installer=Join-Path $env:TEMP ('FrameForge-Python-' + [Guid]::NewGuid().ToString() + '.exe')
  try {
    Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -UseBasicParsing -OutFile $installer
    $sig=Get-AuthenticodeSignature -FilePath $installer
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'No se pudo verificar la firma del instalador de Python.' }
    $dest=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311'
    $args='/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_pip=1 Include_tcltk=1 TargetDir="' + $dest + '"'
    $p=Start-Process -FilePath $installer -ArgumentList $args -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Python terminó con código $($p.ExitCode)." }
    return (Join-Path $dest 'python.exe')
  } finally { Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue }
}
function Pip {
  & $vp -m pip --disable-pip-version-check @args
  if ($LASTEXITCODE -ne 0) { throw "Falló pip (código $LASTEXITCODE)." }
}
if ($Mode -ne 'Update') {
  if (!(Test-Path -LiteralPath $vp)) {
    $python=Find-Python
    if (!$python) { $python=Install-Python }
    if (!(Test-Path -LiteralPath $python)) { throw 'Python 3.11 no está disponible.' }
    Say 'Creando entorno privado...'
    & $python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual.' }
  }
  Say 'Instalando dependencias básicas...'
  Pip install --upgrade pip setuptools wheel
  Pip install 'PySide6-Essentials==6.8.3' 'scipy==1.13.1' 'opencv-python-headless==4.11.0.86' 'psutil>=5.9,<8' 'numpy==1.26.4' 'Pillow>=10.4,<13' 'imageio-ffmpeg>=0.5,<1'
  if ($Mode -eq 'CPU' -or $Mode -eq 'GPU') {
    Say "Instalando SAM 2 y PyTorch para $Mode..."
    if ($Mode -eq 'CPU') { Pip install 'torch==2.7.1+cpu' 'torchvision==0.22.1+cpu' --index-url 'https://download.pytorch.org/whl/cpu' }
    else { Pip install 'torch==2.7.1+cu128' 'torchvision==0.22.1+cu128' --index-url 'https://download.pytorch.org/whl/cu128' }
    $env:SAM2_BUILD_CUDA='0'
    Pip install --no-build-isolation 'https://github.com/facebookresearch/sam2/archive/refs/heads/main.zip'
    & $vp -c "import torch; from sam2.build_sam import build_sam2_video_predictor; print('SAM 2 OK; CUDA disponible:', torch.cuda.is_available())"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo importar SAM 2.' }
  }
  @{mode=$Mode} | ConvertTo-Json | Set-Content -LiteralPath $profile -Encoding UTF8
}
& $vp -c "import PySide6.QtWidgets, PIL, numpy, scipy.ndimage, cv2, psutil, imageio_ffmpeg; print('FrameForge OK')"
if ($LASTEXITCODE -ne 0) { throw 'La verificación de dependencias básicas falló.' }
if (!$ManagedBySetup -and !(Test-Path -LiteralPath (Join-Path $TargetDir "unins000.exe"))) {
  $ws=New-Object -ComObject WScript.Shell
  $desktop=[Environment]::GetFolderPath('Desktop')
  $start=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\FrameForge Studio'
  New-Item -ItemType Directory -Force -Path $start | Out-Null
  foreach ($lnk in @((Join-Path $desktop 'FrameForge Studio.lnk'),(Join-Path $start 'FrameForge Studio.lnk'))) {
    $sc=$ws.CreateShortcut($lnk)
    $sc.TargetPath=Join-Path $venv 'Scripts\pythonw.exe'
    $sc.Arguments='"' + (Join-Path $TargetDir 'app.py') + '"'
    $sc.WorkingDirectory=$TargetDir
    $sc.IconLocation=(Join-Path $TargetDir 'FrameForge.ico')
    $sc.Description='FrameForge Studio'
    $sc.Save()
  }
}
if ($Mode -ne 'Update' -and $Language) {
  $locale='es'
  if ($Language -eq 'english') { $locale='en' }
  Set-Content -LiteralPath (Join-Path $TargetDir 'language.txt') -Value $locale -Encoding ASCII
}
if ($Mode -in @('CPU','GPU')) {
  & $vp (Join-Path $TargetDir 'app.py') --models
  if ($LASTEXITCODE -ne 0) { Say 'Puedes descargar modelos desde el editor.' }
}
Say 'Instalación finalizada.'
exit 0
