@echo off
echo.
echo ╔══════════════════════════════════════════════╗
echo ║        AI Video Generator - Starting        ║
echo ╚══════════════════════════════════════════════╝
echo.

:: Load env vars from backend\.env
for /f "tokens=1,2 delims==" %%a in (backend\.env) do set %%a=%%b

:: Start backend in new window
echo Starting Flask backend on port 5000...
start "AvatarAI Backend" cmd /k "cd backend && venv\Scripts\activate.bat && python app.py"

:: Wait a moment then start frontend
timeout /t 3 /nobreak >nul

echo Starting React frontend on port 3000...
start "AvatarAI Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo   Backend  ^>  http://localhost:5000
echo   Frontend ^>  http://localhost:3000
echo.
echo   Opening browser...
timeout /t 4 /nobreak >nul
start http://localhost:3000
echo.
echo   Close this window or the terminal windows to stop the servers.
pause
