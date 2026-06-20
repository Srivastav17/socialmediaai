@echo off
REM Convenience launcher for Windows Task Scheduler.
REM Point the scheduled task at this file (Start in = this folder).
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    python main.py
)
