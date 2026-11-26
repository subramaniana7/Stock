param([Parameter(Mandatory=$true)][ValidateSet('weekly','monthly')][string]$Kind,[string]$ReportFolder=$PSScriptRoot,[string]$PythonExecutable=(Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe'))
$nseName=if($Kind -eq 'weekly'){'NSE500 Weekly OHLC'}else{'NSE500 Monthly OHLC'}
& (Join-Path $PSScriptRoot 'install_evening_schedules.ps1') -ReportFolder $ReportFolder -PythonExecutable $PythonExecutable -TaskName $nseName -CreateOnly
