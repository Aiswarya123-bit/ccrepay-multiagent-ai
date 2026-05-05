#!/bin/bash
set -e
echo "========================================"
echo "  CC Repayment Multi-Agent AI System"
echo "  Using: Groq API (llama3-8b-8192)"
echo "========================================"

# Check venv
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

# Check Groq key
source .env 2>/dev/null || true
if [ -z "$GROQ_API_KEY" ] || [ "$GROQ_API_KEY" = "gsk_your_groq_api_key_here" ]; then
    echo ""
    echo "ERROR: GROQ_API_KEY not set in .env"
    echo "Get your free key at: https://console.groq.com"
    echo "Then add it to .env:  GROQ_API_KEY=gsk_xxxx"
    echo ""
    exit 1
fi

echo "Installing dependencies..."
pip install -r requirements.txt -q

echo "Seeding database..."
python infra/scripts/seed_db.py

echo "Ingesting policy documents..."
python infra/scripts/ingest_policies.py

echo "Training fraud model..."
python ml/training/train_fraud_model.py

echo ""
echo "Starting services..."

uvicorn backend.main:app --port 8000 &
BACKEND_PID=$!
sleep 2

streamlit run frontend/customer/app.py --server.port 8501 &
CUSTOMER_PID=$!

streamlit run frontend/employee/app.py --server.port 8502 &
EMPLOYEE_PID=$!

echo ""
echo "========================================"
echo "  All services running!"
echo ""
echo "  Customer Portal:  http://localhost:8501"
echo "  Employee Portal:  http://localhost:8502"
echo "  API Docs:         http://localhost:8000/docs"
echo ""
echo "  Login password: password123"
echo "  Customers: alice@example.com, bob@example.com..."
echo "  Employees: emp.sarah@mockbank.com"
echo "========================================"
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID $CUSTOMER_PID $EMPLOYEE_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
