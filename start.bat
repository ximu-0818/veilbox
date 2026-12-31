@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [VeilBox] Starting Privacy Sandbox Controller...
".venv\Scripts\python.exe" run.py
pause
