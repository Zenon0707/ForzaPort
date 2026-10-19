@echo off
cd /d "%~dp0"
python app/desktop.py
if errorlevel 1 pause
