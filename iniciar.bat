@echo off
:: Lanzador de DJ AutoMix System
cd /d "%~dp0"
backend-python\.venv\Scripts\python.exe start_all.py
if %errorLevel% neq 0 (
    echo.
    echo [ERROR] start_all.py termino con un error.
    pause
)
