@echo off
title AIGovern Start Script
echo Starting AIGovern Agentic AI SaaS...

cd /d "%~dp0\backend"

:: Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
)

:: Activate virtual environment
call venv\Scripts\activate.bat

:: Install requirements
echo Installing backend requirements...
pip install -r requirements.txt

:: Run seed (without --force)
echo Running database seed...
python seed.py

:: Start backend in a new window
echo Starting FastAPI backend...
start "AIGovern Backend" cmd /c "cd /d %~dp0\backend && call venv\Scripts\activate.bat && uvicorn main:app --reload --port 8000"

:: Start frontend
cd /d "%~dp0\frontend"
if exist "package.json" (
    echo Starting Next.js frontend...
    :: Using npm install first if node_modules doesn't exist
    if not exist "node_modules" (
        echo Installing frontend dependencies...
        npm install
    )
    start "AIGovern Frontend" cmd /c "cd /d %~dp0\frontend && npm run dev"
) else (
    echo Frontend directory or package.json not found. Skipping frontend start.
)

:: Open browser
echo Opening browser...
start http://localhost:3000

echo Startup complete.
pause
