@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto verify
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 goto try_python
py -3.12 -m venv .venv
if errorlevel 1 goto failed
goto verify
:try_python
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if errorlevel 1 goto need_python
python -m venv .venv
if errorlevel 1 goto failed
:verify
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto failed
".venv\Scripts\python.exe" study.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" compare_snapshot.py
if errorlevel 1 goto failed
echo.
echo PASS - tests and archive summaries match. Send this line back to the project chat.
pause
exit /b 0
:need_python
echo Python 3.12 is required for this tested configuration. See README.md, Windows setup.
pause
exit /b 1
:failed
echo Check stopped. Copy the error just above this message back to the project chat.
pause
exit /b 1
