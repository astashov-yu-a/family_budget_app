@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python manage.py migrate
start "Учёт расходов — сервер" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && python manage.py runserver"
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8000/
