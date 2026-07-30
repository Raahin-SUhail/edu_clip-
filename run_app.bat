
@echo off
echo Starting EduClip AI...

:: Start Backend
start "EduClip Backend" cmd /k "venv\Scripts\activate && python backend.py"

:: Start Frontend
start "EduClip Frontend" cmd /k "python server.py"

echo.
echo ===================================================
echo EduClip AI is running!
echo Backend: http://localhost:8000
echo Frontend: http://localhost:8080
echo.
echo Please allow a few seconds for servers to start.
echo Then open: http://localhost:8080
echo ===================================================
pause
