$ErrorActionPreference = 'Stop'
$projectPath = $PSScriptRoot
$pythonPath = Join-Path $projectPath '.venv\Scripts\python.exe'
$scriptPath = Join-Path $projectPath 'src\run_daily.py'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Environnement virtuel absent' }
$taskName = 'Carburants-Datamining-Collecte-Quotidienne'
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    throw 'Une tâche portant ce nom existe déjà : aucune modification effectuée.'
}
$action = New-ScheduledTaskAction -Execute $pythonPath -Argument ('"' + $scriptPath + '"') -WorkingDirectory $projectPath
$trigger = New-ScheduledTaskTrigger -Daily -At '18:00'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Collecte du flux officiel, extraction CSV et contrôles à 18 h (heure locale du PC).'
Get-ScheduledTaskInfo -TaskName $taskName
