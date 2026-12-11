@echo off
rem Coleta agora (Camara de Novo Hamburgo, CESPRO e federal), monta o painel e, se a pasta for um
rem repositorio Git com acesso ao GitHub, envia a base para o GitHub (que republica o painel online).
rem Uso: Atualizar-agora.bat                      coleta completa
rem      Atualizar-agora.bat --so-reclassificar   so reaplica as regras (sem internet)
chcp 65001 >nul
cd /d "%~dp0"
if not exist dados\logs mkdir dados\logs
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set HOJE=%%i

set ARGS=%*
set PAUSAR=1
if "%1"=="--agendado" (set ARGS= & set PAUSAR=0)

where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -m pip install -q -r requirements.txt
echo Coletando... (o andamento fica em dados\logs\coleta-%HOJE%.log)
%PY% coletor\coletor.py %ARGS% >> dados\logs\coleta-%HOJE%.log 2>&1
set RC=%ERRORLEVEL%
if %RC%==1 (
  echo A coleta falhou. Veja dados\logs\coleta-%HOJE%.log
  if %PAUSAR%==1 pause
  exit /b 1
)
if %RC%==2 echo Coleta parcial: algumas fontes falharam (detalhes no log e no indicador do painel).

if exist .git (
  git add dados
  git diff --cached --quiet || git commit -q -m "Coleta local %HOJE%"
  git pull -q --rebase && git push -q && echo Base enviada ao GitHub; o painel online sera republicado em alguns minutos.
)
echo Concluido. Abra o painel com Abrir-painel.bat
if %PAUSAR%==1 pause
