@echo off
cd /d "%~dp0"
if not defined PORT set PORT=8501
nvidia-smi -L >nul 2>&1
if errorlevel 1 goto cpu
docker compose -f compose.yaml -f compose.gpu.yaml up -d --build
if not errorlevel 1 goto ready
echo GPU setup failed. Trying CPU.
:cpu
docker compose up -d --build
if errorlevel 1 goto failed
:ready
echo http://localhost:%PORT%
pause
exit /b 0
:failed
echo Check Docker Desktop and the build log above.
pause
exit /b 1
