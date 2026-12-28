param(
  [string]$SourcePath="",
  [string]$TargetDir="$env:LOCALAPPDATA\Programs\FrameForge",
  [switch]$QuietUpdate,
  [switch]$ChangeMode,
  [int]$WaitForPid=0
)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
if ($WaitForPid -gt 0) { Wait-Process -Id $WaitForPid -ErrorAction SilentlyContinue }
if (!$SourcePath) { $SourcePath=Split-Path -Parent $PSScriptRoot }
$SourcePath=(Resolve-Path -LiteralPath ($SourcePath.Trim('"'))).Path.TrimEnd('\')
function Start-Core($mode,$target) {
  $core=Join-Path $PSScriptRoot 'install-core.ps1'
  $target=[IO.Path]::GetFullPath($target.Trim('"')).TrimEnd('\')
  $args='-NoProfile -ExecutionPolicy Bypass -File "'+$core+'" -SourcePath "'+$SourcePath+'" -TargetDir "'+$target+'" -Mode '+$mode
  if ($mode -ne 'Update') { $args += ' -Language ' + $script:uiLang }
  $out=Join-Path $env:TEMP ('FrameForge-'+[Guid]::NewGuid()+'.log')
  $err=$out+'.err'
  $p=Start-Process powershell.exe -ArgumentList $args -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
  $null=$p.Handle
  return @{Process=$p;Out=$out;Err=$err}
}
if ($QuietUpdate) {
  $j=Start-Core 'Update' $TargetDir; $j.Process.WaitForExit()
  if ($j.Process.ExitCode -ne 0) { [Windows.Forms.MessageBox]::Show("No se pudo actualizar. Registro: "+$j.Err,'FrameForge') | Out-Null }
  else {
    $exe=Join-Path $TargetDir '.venv\Scripts\pythonw.exe'
    Start-Process -FilePath $exe -WorkingDirectory $TargetDir -ArgumentList ('"'+(Join-Path $TargetDir 'app.py')+'"')
  }
  exit $j.Process.ExitCode
}
$script:uiLang='spanish'
$langForm=New-Object Windows.Forms.Form
$langForm.Text='FrameForge | Idioma / Language'
$langForm.StartPosition='CenterScreen'
$langForm.ClientSize=New-Object Drawing.Size(345,80)
foreach($choice in @('Español','English')){
  $b=New-Object Windows.Forms.Button
  $b.Text=$choice
  $x=15
  if($choice -eq 'English'){$x=178}
  $b.Location=New-Object Drawing.Point($x,20)
  $b.Size=New-Object Drawing.Size(150,40)
  $b.Add_Click({if($this.Text -eq 'English'){$script:uiLang='english'}; $langForm.DialogResult='OK'})
  $langForm.Controls.Add($b)
}
if ($langForm.ShowDialog() -ne 'OK') {exit 0}
function LocalText($es,$en){if($script:uiLang -eq 'english'){return $en}; return $es}
$form=New-Object Windows.Forms.Form
$form.Text=(LocalText 'FrameForge Studio | Configuración' 'FrameForge Studio | Setup'); $form.Size=New-Object Drawing.Size(690,620)
$form.StartPosition='CenterScreen'; $form.FormBorderStyle='FixedDialog'; $form.MaximizeBox=$false
$form.BackColor=[Drawing.Color]::FromArgb(13,19,30); $form.ForeColor=[Drawing.Color]::FromArgb(235,242,251)
$form.Font=New-Object Drawing.Font('Segoe UI',10)
function Label($text,$x,$y,$w,$h) {
  $l=New-Object Windows.Forms.Label; $l.Text=$text; $l.Location=New-Object Drawing.Point($x,$y); $l.Size=New-Object Drawing.Size($w,$h); $form.Controls.Add($l); return $l
}
$brand=Label 'FrameForge Studio 2.3.0' 24 18 620 42
$brand.Font=New-Object Drawing.Font('Segoe UI',22,[Drawing.FontStyle]::Bold); $brand.ForeColor=[Drawing.Color]::Aquamarine
$null=Label (LocalText 'Selecciona un motor. Podrás cambiarlo más adelante desde el programa.' 'Choose a processing engine. You can change it later.') 27 64 620 34
$null=Label (LocalText 'Carpeta de instalación' 'Installation folder') 27 102 620 24
$path=New-Object Windows.Forms.TextBox; $path.Text=$TargetDir; $path.Location=New-Object Drawing.Point(27,128); $path.Size=New-Object Drawing.Size(504,28); $path.ReadOnly=$ChangeMode.IsPresent; $form.Controls.Add($path)
$browse=New-Object Windows.Forms.Button; $browse.Text=(LocalText 'Examinar' 'Browse'); $browse.Location=New-Object Drawing.Point(539,126); $browse.Size=New-Object Drawing.Size(103,30); $browse.Enabled=!$ChangeMode; $form.Controls.Add($browse)
$browse.Add_Click({ $d=New-Object Windows.Forms.FolderBrowserDialog; if($d.ShowDialog() -eq 'OK'){$path.Text=$d.SelectedPath} })
$choices=@(
  @((LocalText 'CPU + SAM 2 (recomendado sin NVIDIA)' 'CPU + SAM 2 (no NVIDIA required)'),(LocalText 'IA para seleccionar cualquier objeto. Intel/AMD; no descarga CUDA. Puede ser lento.' 'AI on Intel/AMD without CUDA. Processing may be slow.')),
  @('NVIDIA + SAM 2',(LocalText 'IA acelerada con una GPU compatible. También permite usar CPU; descarga más grande.' 'GPU acceleration on compatible hardware. Includes CPU support. Larger download.')),
  @((LocalText 'Ligero · Color' 'Light · Color'),(LocalText 'Sin PyTorch ni CUDA en una instalación nueva. Incluye puntos y trazos.' 'No PyTorch or CUDA on a fresh install. Includes points and strokes.'))
)
$radios=@()
for($i=0;$i -lt 3;$i++){
  $y=171+72*$i
  $r=New-Object Windows.Forms.RadioButton; $r.Text=$choices[$i][0]; $r.Location=New-Object Drawing.Point(27,$y); $r.Size=New-Object Drawing.Size(615,25); $r.ForeColor=[Drawing.Color]::Aquamarine; $form.Controls.Add($r); $radios+= $r
  $null=Label $choices[$i][1] 51 ($y+26) 591 43
}
$radios[0].Checked=$true
$profile=Join-Path $TargetDir 'install-profile.json'
if(Test-Path -LiteralPath $profile){try{$m=(Get-Content -Raw -LiteralPath $profile|ConvertFrom-Json).mode; if($m -eq 'GPU'){$radios[1].Checked=$true}; if($m -eq 'Color'){$radios[2].Checked=$true}}catch{}}
$log=New-Object Windows.Forms.TextBox; $log.Multiline=$true; $log.ReadOnly=$true; $log.ScrollBars='Vertical'; $log.Location=New-Object Drawing.Point(27,391); $log.Size=New-Object Drawing.Size(615,117); $form.Controls.Add($log)
$go=New-Object Windows.Forms.Button; $go.Text=(LocalText 'Instalar / cambiar motor' 'Install / change engine'); $go.Location=New-Object Drawing.Point(427,525); $go.Size=New-Object Drawing.Size(215,36); $form.Controls.Add($go)
$script:active=$false
$form.Add_FormClosing({param($sender,$event) if($script:active){$event.Cancel=$true}})
$go.Add_Click({
  $go.Enabled=$false; $browse.Enabled=$false; $path.Enabled=$false; foreach($r in $radios){$r.Enabled=$false}; $script:active=$true
  try {
    $mode='CPU'; if($radios[1].Checked){$mode='GPU'}; if($radios[2].Checked){$mode='Color'}
    $j=Start-Core $mode $path.Text
    while(!$j.Process.HasExited){
      $log.Text=(Get-Content -LiteralPath $j.Out -Tail 60 -ErrorAction SilentlyContinue)-join "`r`n"; $log.SelectionStart=$log.TextLength; $log.ScrollToCaret()
      [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 400
    }
    $j.Process.WaitForExit()
    $log.Text=((Get-Content -LiteralPath $j.Out -Tail 100 -ErrorAction SilentlyContinue)-join "`r`n")+"`r`n"+((Get-Content -LiteralPath $j.Err -Tail 50 -ErrorAction SilentlyContinue)-join "`r`n")
    if($j.Process.ExitCode -ne 0){throw "La instalación falló. Registro: $($j.Err)"}
    [Windows.Forms.MessageBox]::Show((LocalText 'Listo. Abre FrameForge desde el menú Inicio.' 'Done. Open FrameForge from the Start menu.'),'FrameForge') | Out-Null
    $script:active=$false; $form.Close()
  } catch { [Windows.Forms.MessageBox]::Show($_.Exception.Message,'FrameForge')|Out-Null }
  finally { $script:active=$false; $go.Enabled=$true; $browse.Enabled=!$ChangeMode; $path.Enabled=$true; foreach($r in $radios){$r.Enabled=$true} }
})
[void]$form.ShowDialog()
