@echo off
cd /d "%~dp0"

echo Starting FoodFresh API...
start /b python -m uvicorn backend.app.main:app --port 8000

timeout /t 3 /nobreak >nul

echo Starting FoodFresh Frontend...
cd frontend
python -m streamlit run app.py

pause
