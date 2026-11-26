param([string]$ReportFolder=$PSScriptRoot,[string]$PythonExecutable=(Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe'))
& (Join-Path $PSScriptRoot 'install_evening_schedules.ps1') -ReportFolder $ReportFolder -PythonExecutable $PythonExecutable -TaskName 'NSE Monthly OHLC' -CreateOnly
