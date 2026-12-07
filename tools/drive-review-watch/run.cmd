@echo off
cd /d "%~dp0"
if not exist logs mkdir logs
python -X utf8 "%~dp0watch.py" --once >> "%~dp0logs\run.log" 2>&1
