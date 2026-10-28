@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 goto fail
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama from https://ollama.com/download/windows, then run this setup again.
 goto fail
)
ollama pull qwen3:8b-q4_K_M
if errorlevel 1 goto fail
echo Setup complete. Open start.bat to launch JARVIS.
pause
exit /b 0
:fail
echo Setup did not finish. Read the error above. Python 3.12 and a running Ollama are required.
pause
exit /b 1
