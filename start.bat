@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado. Criando com uv...
    uv venv --python 3.11 .venv
    if errorlevel 1 goto :fail_setup
    uv pip install --python .venv playwright python-dotenv
    if errorlevel 1 goto :fail_setup
    ".venv\Scripts\python.exe" -m playwright install chromium
    if errorlevel 1 goto :fail_setup
)

if not exist "data\mt_browser_profile" (
    echo.
    echo Nenhuma sessao salva ainda. Abrindo login unico...
    echo Uma janela do Chrome vai abrir - loga na conta do MetaTrader manualmente ^(ate 5 min^).
    echo.
    ".venv\Scripts\python.exe" scripts\mt_login_once.py
    if not exist "data\mt_browser_profile" (
        echo Login nao foi confirmado a tempo. Rode start.bat de novo quando puder logar.
        pause
        exit /b 1
    )
)

echo.
echo === Scalpx - modo paper ===
echo Nenhuma ordem real e enviada em nenhum momento - so leitura de preco e simulacao.
echo Fecha esta janela ou Ctrl+C pra parar de vez. Reinicia sozinho se cair.
echo.

:loop
echo [%date% %time%] Iniciando coleta...
".venv\Scripts\python.exe" scripts\run_paper_mode.py
echo [%date% %time%] Processo parou ^(codigo %errorlevel%^). Reiniciando em 15s...
timeout /t 15 /nobreak > nul
goto :loop

:fail_setup
echo Falha configurando o ambiente. Confere se 'uv' esta instalado e no PATH.
pause
exit /b 1
