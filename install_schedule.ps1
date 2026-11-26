param([string]$ReportFolder=$PSScriptRoot,[Parameter(Mandatory=$true)][string]$PythonExecutable)
& (Join-Path $PSScriptRoot 'install_evening_schedules.ps1') -ReportFolder $ReportFolder -PythonExecutable $PythonExecutable -TaskName 'NSE Weekly OHLC' -CreateOnly
