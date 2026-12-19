@echo off
title SubForge — Drag and Drop Subtitle Generator
cd /d "%~dp0"
if "%~1"=="" (
    echo Drag and drop one or more movie files onto this launcher to create .en.srt subtitles.
    pause
    exit /b 0
)
".venv\Scripts\python.exe" -m subforge.cli --online %*
echo.
echo Finished! Press any key to close.
pause >nul
