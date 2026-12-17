# Overnight runner: restarts Claude Code until docs/NIGHT_PLAN.md is finished or 09:00.
# Waits and retries automatically when the usage limit is hit.
$ErrorActionPreference = "Continue"
Set-Location "D:\Saans Saathi"
New-Item -ItemType Directory -Force "night_logs" | Out-Null
$deadline = (Get-Date).Date.AddHours(9)
if ((Get-Date) -ge $deadline) { $deadline = $deadline.AddDays(1) }
$run = 0
while ((Get-Date) -lt $deadline -and -not (Test-Path "NIGHT_DONE.md")) {
  $run++
  $ts = Get-Date -Format "yyyyMMdd_HHmmss"
  $log = "night_logs\run_${run}_$ts.log"
  Write-Host "[$(Get-Date -Format HH:mm)] Run $run starting (log: $log)"
  $start = Get-Date
  claude -p "Follow docs/NIGHT_PROMPT.md exactly. Continue from docs/NIGHT_PLAN.md." --permission-mode acceptEdits *>&1 | Tee-Object -FilePath $log
  $mins = ((Get-Date) - $start).TotalMinutes
  $out = Get-Content -Raw $log -ErrorAction SilentlyContinue
  if ($out -match "(?i)(usage limit|limit reached|limit will reset|resets at|rate.?limit|overloaded)") {
    Write-Host "[$(Get-Date -Format HH:mm)] Limit hit. Sleeping 20 minutes, then retrying."
    Start-Sleep -Seconds 1200
  } elseif ($mins -lt 1) {
    Write-Host "[$(Get-Date -Format HH:mm)] Run ended in under a minute. Sleeping 5 minutes."
    Start-Sleep -Seconds 300
  } else {
    Start-Sleep -Seconds 20
  }
}
Write-Host "[$(Get-Date -Format HH:mm)] Night runner finished. See docs\MORNING_REPORT.md"
