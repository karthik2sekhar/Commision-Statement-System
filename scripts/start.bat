@echo off
echo 🚀 Starting Commission Statement System
echo =====================================

echo.
echo 📋 Checking Python virtual environment...
if not exist "backend\venv\" (
    echo Creating Python virtual environment...
    cd backend
    python -m venv venv
    cd ..
)

echo.
echo 📦 Installing Python dependencies...
cd backend
call venv\Scripts\activate
pip install -r requirements.txt

echo.
echo 🗄️ Setting up database...
python ..\scripts\setup.py

echo.
echo 🔧 Starting backend server...
start "Backend Server" cmd /k "venv\Scripts\activate && python main.py"

cd ..\frontend

echo.
echo 📦 Installing Node.js dependencies...
call npm install

echo.
echo 🎨 Starting frontend server...
start "Frontend Server" cmd /k "npm start"

echo.
echo ✅ System startup complete!
echo.
echo 📋 Access the application:
echo    - Frontend: http://localhost:3000
echo    - Backend API: http://localhost:8000
echo    - API Docs: http://localhost:8000/docs
echo.
echo 💡 Remember to configure your .env file with API keys!

pause