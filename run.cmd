@echo off
rem Starts the driver without a console window. Log: deck.log
cd /d "%~dp0"
start "" .venv\Scripts\pythonw.exe deck.py
