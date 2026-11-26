param(
 [string]$ReportFolder=$PSScriptRoot,
 [ValidateSet('NSE Weekly OHLC','NSE Monthly OHLC','NSE500 Weekly OHLC','NSE500 Monthly OHLC')]
 [string[]]$TaskName=@('NSE Weekly OHLC','NSE Monthly OHLC','NSE500 Weekly OHLC','NSE500 Monthly OHLC'),
 [string]$PythonExecutable=(Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe'),
 [switch]$CreateOnly
)
$ErrorActionPreference='Stop'
$nseFolder=(Resolve-Path -LiteralPath $ReportFolder).Path
if((Get-TimeZone).Id -ne 'India Standard Time'){throw 'Expected India Standard Time'}
$nseUser=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$nseNS='http://schemas.microsoft.com/windows/2004/02/mit/task'
$nseScripts=@{'NSE Weekly OHLC'='scheduled_update.py';'NSE Monthly OHLC'='monthly_update.py';'NSE500 Weekly OHLC'='nifty500_update.py';'NSE500 Monthly OHLC'='nifty500_update.py'}
foreach($nseName in $TaskName){
 $nseExisting=Get-ScheduledTask -TaskName $nseName -ErrorAction SilentlyContinue
 if($CreateOnly -and $nseExisting){throw "Task already exists: $nseName"}
 if($nseExisting){
  if($nseExisting.State -eq 'Running'){throw "Task is running: $nseName"}
  [xml]$nseXml=Export-ScheduledTask -TaskName $nseName
 }else{
  $nsePython=(Resolve-Path -LiteralPath $PythonExecutable).Path
  $nseArgs='"'+(Join-Path $nseFolder $nseScripts[$nseName])+'"'
  if($nseName -like 'NSE500*'){$nseArgs+=' --kind '+$(if($nseName -like '*Weekly*'){'weekly'}else{'monthly'})}
  $nseAction=New-ScheduledTaskAction -Execute $nsePython -Argument $nseArgs -WorkingDirectory $nseFolder
  $nsePrincipal=New-ScheduledTaskPrincipal -UserId $nseUser -LogonType Interactive -RunLevel Limited
  $nseSettings=New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew
  $nseLogon=New-ScheduledTaskTrigger -AtLogOn -User $nseUser;$nseLogon.Delay='PT1M'
  $nseDefinition=New-ScheduledTask -Action $nseAction -Principal $nsePrincipal -Settings $nseSettings -Trigger $nseLogon
  # New tasks can be registered directly after assigning the same polling triggers.
  $nsePoll=New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours(19))
  $nsePoll.Repetition=(New-ScheduledTaskTrigger -Once -At ([datetime]::Today.AddHours(19)) -RepetitionInterval (New-TimeSpan -Minutes 30) -RepetitionDuration (New-TimeSpan -Hours 4 -Minutes 1)).Repetition
  $nseMorning=New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours(9))
  $nseDefinition.Triggers=@($nsePoll,$nseMorning,$nseLogon)
  $nseDefinition.Description='Closing-evening reports: 19:00-23:00 IST every 30 minutes; 09:00 and sign-in catch-up. Python gates the last weekly trading day / final calendar day of month.'
  Register-ScheduledTask -TaskName $nseName -InputObject $nseDefinition | Out-Null
  Export-ScheduledTask -TaskName $nseName | Set-Content -LiteralPath (Join-Path $nseFolder ($nseName+' Task Scheduler.xml')) -Encoding utf8
  continue
 }
 $nseManager=[System.Xml.XmlNamespaceManager]::new($nseXml.NameTable);$nseManager.AddNamespace('t',$nseNS)
 $nseTriggers=$nseXml.SelectSingleNode('/t:Task/t:Triggers',$nseManager)
 foreach($nseOld in @($nseTriggers.ChildNodes)){if($nseOld.LocalName -ne 'LogonTrigger'){[void]$nseTriggers.RemoveChild($nseOld)}}
 foreach($nseHour in @(19,9)){
  $nseTrigger=$nseXml.CreateElement('CalendarTrigger',$nseNS)
  if($nseHour -eq 19){
   $nseRepeat=$nseXml.CreateElement('Repetition',$nseNS)
   foreach($nsePair in @(@('Interval','PT30M'),@('Duration','PT4H1M'),@('StopAtDurationEnd','false'))){$nseChild=$nseXml.CreateElement($nsePair[0],$nseNS);$nseChild.InnerText=$nsePair[1];[void]$nseRepeat.AppendChild($nseChild)}
   [void]$nseTrigger.AppendChild($nseRepeat)
  }
  $nseBoundary=$nseXml.CreateElement('StartBoundary',$nseNS);$nseBoundary.InnerText=([datetime]::Today.AddHours($nseHour)).ToString('yyyy-MM-ddTHH:mm:ss')+'+05:30';[void]$nseTrigger.AppendChild($nseBoundary)
  $nseEnabled=$nseXml.CreateElement('Enabled',$nseNS);$nseEnabled.InnerText='true';[void]$nseTrigger.AppendChild($nseEnabled)
  $nseDaily=$nseXml.CreateElement('ScheduleByDay',$nseNS);$nseDays=$nseXml.CreateElement('DaysInterval',$nseNS);$nseDays.InnerText='1';[void]$nseDaily.AppendChild($nseDays);[void]$nseTrigger.AppendChild($nseDaily)
  [void]$nseTriggers.AppendChild($nseTrigger)
 }
 $nseRestart=$nseXml.SelectSingleNode('/t:Task/t:Settings/t:RestartOnFailure',$nseManager)
 if($nseRestart){[void]$nseRestart.ParentNode.RemoveChild($nseRestart)}
 $nseXml.SelectSingleNode('/t:Task/t:RegistrationInfo/t:Description',$nseManager).InnerText='Closing-evening reports: 19:00-23:00 IST every 30 minutes; 09:00 and sign-in catch-up. Python gates the last weekly trading day / final calendar day of month.'
 Register-ScheduledTask -TaskName $nseName -Xml $nseXml.OuterXml -Force | Out-Null
 Export-ScheduledTask -TaskName $nseName | Set-Content -LiteralPath (Join-Path $nseFolder ($nseName+' Task Scheduler.xml')) -Encoding utf8
}
foreach($nseName in $TaskName){$nseInfo=Get-ScheduledTaskInfo -TaskName $nseName;[pscustomobject]@{TaskName=$nseName;NextCheck=$nseInfo.NextRunTime;LastTaskResult=$nseInfo.LastTaskResult}}
