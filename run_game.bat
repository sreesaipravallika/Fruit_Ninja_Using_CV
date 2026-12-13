@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" fruit_ninja.py
) else (
    python fruit_ninja.py
)
pause