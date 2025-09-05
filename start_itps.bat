@echo off
echo Starting ITPS Standalone Trip Management System
echo ==================================================

rem Create necessary directories
if not exist logs mkdir logs
if not exist data mkdir data

rem Start services
echo Starting Docker services...
docker-compose up -d

rem Wait for services to be ready
echo Waiting for services to start...
timeout /t 10 /nobreak >nul

echo.
echo ITPS System Started Successfully!
echo.
echo Web Interface: http://localhost:8000
echo Email Processing: Active
echo Admin Panel: http://localhost:8000/admin
echo.
echo To monitor logs:
echo    docker-compose logs -f itps-api
echo.
echo To stop system:
echo    docker-compose down
echo.
pause
