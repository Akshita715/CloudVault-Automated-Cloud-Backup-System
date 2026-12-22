@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python app.py backup sample_files
  python app.py history
) else (
  py -3 app.py backup sample_files
  py -3 app.py history
)
pause
