param(
  [string]$SourcePath = "",
  [string]$TargetDir = "$env:LOCALAPPDATA\Programs\FrameForge",
  [switch]$QuietUpdate
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

function Run-CoreInstall {
  param([string]$Mode,[string]$Source,[string]$Target)
  $core = Join-Path $PSScriptRoot 'install-core.ps1'
  $args = "-NoProfile -ExecutionPolicy Bypass -File `"$core`" -SourcePath `"$Source`" -TargetDir `"$Target`" -Mode $Mode"
  $outLog = Join-Path $env:TEMP 'FrameForge-Install.log'
  $errLog = Join-Path $env:TEMP 'FrameForge-Install-error.log'
  Remove-Item $outLog,$errLog -Force -ErrorAction SilentlyContinue
  $p = Start-Process powershell.exe -ArgumentList $args -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog
  if (Test-Path $outLog) { $script:LastInstallLog = Get-Content $outLog -Raw }
  if (Test-Path $errLog) { $script:LastInstallLog += "`r`n" + (Get-Content $errLog -Raw) }
  return $p.ExitCode
}

if (-not $SourcePath) { $SourcePath = Split-Path -Parent $PSScriptRoot }
$SourcePath = (Resolve-Path $SourcePath).Path
if ($QuietUpdate) {
  exit (Run-CoreInstall -Mode 'Update' -Source $SourcePath -Target $TargetDir)
}

$form = New-Object Windows.Forms.Form
$form.Text = 'Instalador de FrameForge Studio'
$form.Size = New-Object Drawing.Size(650,510)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.BackColor = [Drawing.Color]::FromArgb(13,19,30)
$form.ForeColor = [Drawing.Color]::FromArgb(235,242,251)
$form.Font = New-Object Drawing.Font('Segoe UI',10)

$brand = New-Object Windows.Forms.Label
$brand.Text = 'FRAMEFORGE STUDIO'
$brand.Font = New-Object Drawing.Font('Segoe UI',20,[Drawing.FontStyle]::Bold)
$brand.ForeColor = [Drawing.Color]::FromArgb(112,224,194)
$brand.Location = New-Object Drawing.Point(26,20); $brand.Size = New-Object Drawing.Size(560,38)
$form.Controls.Add($brand)
$sub = New-Object Windows.Forms.Label
$sub.Text = 'Instalación sencilla · Procesamiento local · Sin subir tus videos'
$sub.Location = New-Object Drawing.Point(29,61); $sub.Size = New-Object Drawing.Size(580,25)
$sub.ForeColor = [Drawing.Color]::FromArgb(160,175,196); $form.Controls.Add($sub)

$pathLabel = New-Object Windows.Forms.Label
$pathLabel.Text = 'Carpeta de instalación'
$pathLabel.Location = New-Object Drawing.Point(29,105); $pathLabel.Size = New-Object Drawing.Size(560,22); $form.Controls.Add($pathLabel)
$pathBox = New-Object Windows.Forms.TextBox
$pathBox.Text = $TargetDir; $pathBox.Location = New-Object Drawing.Point(29,132); $pathBox.Size = New-Object Drawing.Size(480,28)
$form.Controls.Add($pathBox)
$browse = New-Object Windows.Forms.Button
$browse.Text = 'Examinar…'; $browse.Location = New-Object Drawing.Point(518,130); $browse.Size = New-Object Drawing.Size(90,30)
$browse.Add_Click({ $d=New-Object Windows.Forms.FolderBrowserDialog; $d.SelectedPath=$pathBox.Text; if($d.ShowDialog() -eq 'OK'){$pathBox.Text=$d.SelectedPath} })
$form.Controls.Add($browse)

$modeLabel = New-Object Windows.Forms.Label
$modeLabel.Text = 'Motor de procesamiento'
$modeLabel.Location = New-Object Drawing.Point(29,178); $modeLabel.Size = New-Object Drawing.Size(560,22); $form.Controls.Add($modeLabel)
$modeBox = New-Object Windows.Forms.ComboBox
$modeBox.DropDownStyle = 'DropDownList'; $modeBox.Location = New-Object Drawing.Point(29,205); $modeBox.Size = New-Object Drawing.Size(579,30)
[void]$modeBox.Items.Add('CPU + SAM 2 (compatible con laptops sin NVIDIA)')
[void]$modeBox.Items.Add('GPU NVIDIA + SAM 2 (CUDA 12.8)')
[void]$modeBox.Items.Add('Modo ligero: solo eliminación por color')
$modeBox.SelectedIndex = 0; $form.Controls.Add($modeBox)

$info = New-Object Windows.Forms.Label
$info.Text = 'El instalador puede descargar Python 3.11 si no está instalado. La primera instalación de SAM 2 necesita Internet y varios GB libres.'
$info.Location = New-Object Drawing.Point(29,250); $info.Size = New-Object Drawing.Size(580,45)
$info.ForeColor = [Drawing.Color]::FromArgb(160,175,196); $form.Controls.Add($info)
$log = New-Object Windows.Forms.TextBox
$log.Multiline = $true; $log.ReadOnly = $true; $log.ScrollBars = 'Vertical'; $log.BackColor = [Drawing.Color]::FromArgb(22,31,46)
$log.ForeColor = [Drawing.Color]::FromArgb(210,224,238); $log.Location = New-Object Drawing.Point(29,304); $log.Size = New-Object Drawing.Size(579,95)
$form.Controls.Add($log)
$install = New-Object Windows.Forms.Button
$install.Text = 'Instalar FrameForge'; $install.Location = New-Object Drawing.Point(405,418); $install.Size = New-Object Drawing.Size(203,38)
$install.BackColor = [Drawing.Color]::FromArgb(33,130,112); $install.ForeColor = [Drawing.Color]::White; $install.FlatStyle = 'Flat'
$form.Controls.Add($install)
$close = New-Object Windows.Forms.Button
$close.Text = 'Cerrar'; $close.Location = New-Object Drawing.Point(29,418); $close.Size = New-Object Drawing.Size(90,38); $form.Controls.Add($close)
$close.Add_Click({ $form.Close() })
$install.Add_Click({
  $install.Enabled = $false; $close.Enabled = $false; $form.Refresh()
  $mode = @('CPU','GPU','Color')[$modeBox.SelectedIndex]
  $log.Text = "Preparando instalación…`r`nNo cierres esta ventana."
  $form.Refresh()
  try {
    $code = Run-CoreInstall -Mode $mode -Source $SourcePath -Target $pathBox.Text
    if ($script:LastInstallLog) { $log.Text = $script:LastInstallLog; $log.SelectionStart = $log.Text.Length; $log.ScrollToCaret(); $form.Refresh() }
    if ($code -ne 0) { throw "El instalador terminó con código $code. Revisa el registro de instalación." }
    [Windows.Forms.MessageBox]::Show('FrameForge Studio se instaló correctamente. Encontrarás un acceso directo en el escritorio y en el menú Inicio.','Instalación completada','OK','Information') | Out-Null
    $form.Close()
  } catch {
    [Windows.Forms.MessageBox]::Show($_.Exception.Message,'No se pudo completar la instalación','OK','Error') | Out-Null
    $install.Enabled = $true; $close.Enabled = $true
  }
})
[void]$form.ShowDialog()
