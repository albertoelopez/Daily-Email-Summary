@echo off
REM Setup script for Personal AI Assistant (Windows)

echo ==========================================
echo Personal AI Assistant - Setup
echo ==========================================
echo.

REM Check Python
echo Checking Python version...
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Install from python.org
    pause
    exit /b 1
)
echo OK: Python found
echo.

REM Check Ollama
echo Checking Ollama...
curl -s http://localhost:11434 >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama is not running
    echo Start with: ollama serve
    echo Or install from: https://ollama.com/download/windows
    pause
    exit /b 1
)
echo OK: Ollama is running
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv
echo OK: Virtual environment created
echo.

REM Install dependencies
echo Installing dependencies...
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo OK: Dependencies installed
echo.

REM Install Playwright
echo Installing Playwright browsers...
playwright install chromium
echo OK: Playwright installed
echo.

REM Create directories
echo Creating directories...
if not exist logs mkdir logs
if not exist data mkdir data
if not exist config mkdir config
echo OK: Directories created
echo.

REM Copy env file
if not exist .env (
    echo Creating .env file...
    copy .env.example .env
    echo OK: .env created - Please edit with your settings
) else (
    echo OK: .env already exists
)
echo.

REM Pull Ollama model
echo Checking Ollama model...
ollama list | findstr "llama3.1" >nul
if errorlevel 1 (
    echo Pulling llama3.1 model (this may take a while)...
    ollama pull llama3.1
    echo OK: Model downloaded
) else (
    echo OK: llama3.1 already installed
)
echo.

echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Get Gmail API credentials from:
echo    https://console.cloud.google.com/apis/credentials
echo.
echo 2. Save as config\credentials.json
echo.
echo 3. Edit .env with your settings:
echo    notepad .env
echo.
echo 4. Run the assistant:
echo    venv\Scripts\activate
echo    python main.py
echo.
pause
