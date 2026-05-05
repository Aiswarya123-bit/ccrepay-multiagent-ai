@echo off
echo ========================================
echo   CC Repayment Multi-Agent AI System
echo ========================================

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate

echo Installing dependencies...
pip install -r requirements.txt -q

echo Seeding database...
python infra\scripts\seed_db.py

echo Ingesting policy documents...
python infra\scripts\ingest_policies.py

echo Training fraud model...
python ml\training\train_fraud_model.py

echo.
echo Starting services (open 3 terminals manually or use this script)
echo.
start "FastAPI Backend" cmd /k "venv\Scripts\activate && uvicorn backend.main:app --port 8000 --reload"
timeout /t 3
start "Customer Portal" cmd /k "venv\Scripts\activate && streamlit run frontend\customer\app.py --server.port 8501"
start "Employee Portal" cmd /k "venv\Scripts\activate && streamlit run frontend\employee\app.py --server.port 8502"

echo.
echo ========================================
echo   Services starting in separate windows
echo   Backend API:     http://localhost:8000
echo   API Docs:        http://localhost:8000/docs
echo   Customer Portal: http://localhost:8501
echo   Employee Portal: http://localhost:8502
echo ========================================
pause
