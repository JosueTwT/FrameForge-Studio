param([string]$TargetDir)
$ErrorActionPreference='Stop'
$desktop=[Environment]::GetFolderPath('Desktop')
Remove-Item (Join-Path $desktop 'FrameForge Studio.lnk') -Force -ErrorAction SilentlyContinue
$start=Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\FrameForge Studio'
Remove-Item $start -Recurse -Force -ErrorAction SilentlyContinue
$target=[IO.Path]::GetFullPath($TargetDir)
if ((Test-Path $target) -and $target -like "$env:LOCALAPPDATA\Programs\FrameForge*") {
  Start-Sleep -Seconds 1
  Remove-Item $target -Recurse -Force
}
