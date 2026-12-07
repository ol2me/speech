$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$desktop = [Environment]::GetFolderPath("Desktop")
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $desktop "Speech.lnk"))
$link.TargetPath = Join-Path $root "start-local-windows.bat"
$link.WorkingDirectory = $root
$link.Description = "Speech local text to speech"
$link.Save()
Write-Host "Speech shortcut created on your desktop."
