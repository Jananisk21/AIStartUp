@echo off
cd /d "%~dp0backend"
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe goto nopython
call .venv\Scripts\activate.bat
if not exist .venv\ready (
  pip install -r requirements.txt || goto failed
  echo ok> .venv\ready
)
echo Open http://127.0.0.1:8000 (the first start takes about a minute)
python -m uvicorn app.main:app --port 8000
pause
exit /b
:nopython
echo Python was not found. Install Python 3.10 or newer from python.org and tick "Add to PATH".
pause
exit /b 1
:failed
echo Installing the packages failed. Check your internet connection and try again.
pause
exit /b 1
