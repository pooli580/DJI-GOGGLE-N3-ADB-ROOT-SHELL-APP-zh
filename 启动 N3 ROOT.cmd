@echo off
rem One-click launcher: uses the repo-local .venv312 Python and asks for UAC.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-n3root.ps1"
