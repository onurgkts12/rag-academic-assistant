# Guncelleme gorevlerini Windows Gorev Zamanlayici'da acar, kapatir veya durumunu gosterir.
# Varsayilan olarak ikisi de kapalidir; yalnizca "enable" ile acilir.
#   powershell -ExecutionPolicy Bypass -File scripts\schedule_update.ps1 enable|disable|status weekly|term
param(
    [Parameter(Mandatory)][ValidateSet("enable", "disable", "status")][string]$Action,
    [Parameter(Mandatory)][ValidateSet("weekly", "term")][string]$Task
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$python = "$root\.venv\Scripts\pythonw.exe"

if ($Task -eq "weekly") {
    $name = "RAG Haftalik Guncelleme"; $arguments = "--log"; $hours = 2; $label = "her pazartesi 12:00"
} else {
    $name = "RAG Donem Basi Guncelleme"; $arguments = "--full --log"; $hours = 14; $label = "15 Eylul ve 15 Subat 12:00"
}
function Get-Job { Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue }

if ($Action -eq "enable") {
    if (-not (Get-Job)) {
        $job = New-ScheduledTaskAction -Execute $python -Argument "-X utf8 scripts\update_site.py $arguments" -WorkingDirectory $root
        $options = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours $hours)
        if ($Task -eq "weekly") {
            $when = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 12:00
            Register-ScheduledTask -TaskName $name -Action $job -Trigger $when -Settings $options | Out-Null
        } else {
            # PowerShell yillik/aylik tetikleyici sunmuyor; tetikleyici schtasks ile kurulur
            schtasks /Create /TN $name /TR "`"$python`"" /SC MONTHLY /M "FEB,SEP" /D 15 /ST 12:00 /F | Out-Null
            if ($LASTEXITCODE) { throw "Gorev olusturulamadi" }
            Set-ScheduledTask -TaskName $name -Action $job -Settings $options | Out-Null
        }
    }
    Enable-ScheduledTask -TaskName $name | Out-Null
} elseif ($Action -eq "disable" -and (Get-Job)) {
    Disable-ScheduledTask -TaskName $name | Out-Null
}

$current = Get-Job
if (-not $current) { "Kapali (kurulu degil)" } elseif ($current.State -eq "Disabled") { "Kapali" } else { "Acik: $label" }
