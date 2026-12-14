@echo off
cd /d "%~dp0"
..\.venv\Scripts\python.exe -m ingestion.update >> update.log 2>&1