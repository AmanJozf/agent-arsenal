@echo off
title SubForge — Local Subtitle Studio
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [SubForge] Virtual environment not found at .venv\Scripts\python.exe
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m subforge.cli --ui
pause
