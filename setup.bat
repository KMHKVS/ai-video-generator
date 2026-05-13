@echo off
echo.
echo ╔══════════════════════════════════════════════╗
echo ║        AI Video Generator - Setup           ║
echo ╚══════════════════════════════════════════════╝
echo.

:: Check Python
python --version >nul 2>&1 || (echo ERROR: Python not found. Install from python.org & pause & exit /b 1)
:: Check Node
node --version >nul 2>&1 || (echo ERROR: Node.js not found. Install from nodejs.org & pause & exit /b 1)
:: Check ffmpeg
ffmpeg -version >nul 2>&1 || echo WARNING: ffmpeg not found. Download from ffmpeg.org and add to PATH.

echo [OK] Prerequisites checked

:: API Key
cd backend
if not exist .env (
    set /p GROQ_KEY="Enter your Groq API key (get one at console.groq.com): "
    echo GROQ_API_KEY=%GROQ_KEY%> .env
    echo [OK] Created backend\.env
) else (
    echo [OK] backend\.env already exists
)

:: Python venv
echo.
echo Installing Python dependencies...
python -m venv venv
call venv\Scripts\activate.bat
pip install --upgrade pip -q
pip install -r requirements.txt -q
call venv\Scripts\deactivate.bat
echo [OK] Python dependencies installed

:: Node
cd ..\frontend
echo.
echo Installing Node dependencies...
npm install --silent
echo [OK] Node dependencies installed

cd ..
echo.
echo ╔══════════════════════════════════════════════╗
echo ║           Setup Complete!                   ║
echo ╚══════════════════════════════════════════════╝
echo.
echo   Run start.bat to launch the application
echo.
pause
