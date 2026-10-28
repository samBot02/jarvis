@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe goto fail
.venv\Scripts\python -m pip install -r requirements-voice.txt
if errorlevel 1 goto fail
.venv\Scripts\python -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8')"
if errorlevel 1 goto fail
echo Offline voice input ready. Microphone recordings are processed in memory on your CPU.
pause
exit /b 0
:fail
echo Voice setup failed. Run setup.bat first and check the error above.
pause
exit /b 1
