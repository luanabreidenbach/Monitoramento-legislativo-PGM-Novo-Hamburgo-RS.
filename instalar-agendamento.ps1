# Agenda a coleta diária no Windows (de segunda a sexta), para o caso de as fontes recusarem
# conexões vindas dos servidores do GitHub. Uso (PowerShell):
#   powershell -ExecutionPolicy Bypass -File instalar-agendamento.ps1                 (09:00)
#   powershell -ExecutionPolicy Bypass -File instalar-agendamento.ps1 -Hora 08:30
#   powershell -ExecutionPolicy Bypass -File instalar-agendamento.ps1 -Remover
param([string]$Hora = '09:00', [switch]$Remover)
$nome = 'Monitor Legislativo PGM NH'
if ($Remover) {
  Unregister-ScheduledTask -TaskName $nome -Confirm:$false -ErrorAction SilentlyContinue
  Write-Host "Agendamento removido."
  exit
}
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$acao = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c `"$pasta\Atualizar-agora.bat`" --agendado" -WorkingDirectory $pasta
$gatilho = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At $Hora
$conf = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 4)
Register-ScheduledTask -TaskName $nome -Action $acao -Trigger $gatilho -Settings $conf -Force | Out-Null
Write-Host "Coleta agendada de segunda a sexta, às $Hora (se o computador estiver desligado, roda ao ligar)."
