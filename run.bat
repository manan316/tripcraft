@echo off
echo ==================================================
echo   TripCraft — Local Development Server
echo ==================================================

:: Check prerequisites
where python >nul 2>&1 || (
    echo [ERROR] Python not found. Install Python 3.11+ and add to PATH.
    pause
    exit /b 1
)
where node >nul 2>&1 || (
    echo [ERROR] Node.js not found. Install Node.js 18+ and add to PATH.
    pause
    exit /b 1
)

echo.
echo [1/3] Setting up backend...
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat
echo Installing backend dependencies...
pip install -e ".[dev]" >nul 2>&1

echo Running database migrations (SQLite)...
alembic upgrade head

echo.
echo [2/3] Starting backend server (port 8000)...
start "TripCraft Backend" cmd /k "call venv\Scripts\activate.bat && uvicorn app.main:app --reload --port 8000"

echo.
echo [3/3] Setting up and starting frontend...
echo Installing frontend dependencies...
call npm install >nul 2>&1
echo Starting Vite dev server (port 5173)...
echo.
echo --------------------------------------------------
echo   Backend:  http://localhost:8000/docs
echo   Frontend: http://localhost:5173
echo --------------------------------------------------
echo.
call npm run dev
