@echo off
title Career Manager
cd /d "%~dp0"

if exist "runtime\python.exe" (
    "runtime\python.exe" -I -X utf8 -m streamlit run app.py
) else (
    echo No portable runtime found, using the installed Python.
    python -m streamlit run app.py
)
if errorlevel 1 pause
