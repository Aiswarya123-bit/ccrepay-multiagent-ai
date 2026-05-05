# Credit Card Repayment — Multi-Agent AI System

**Stack:** Python · FastAPI · PostgreSQL · Groq API (llama3, free) · ChromaDB · scikit-learn · Streamlit

---

## Prerequisites

| Tool | Install |
|------|---------|
| Python 3.11+ | https://python.org |
| PostgreSQL 15+ | https://postgresql.org OR `brew install postgresql@15` |
| Groq API Key (FREE) | https://console.groq.com — sign up, copy key |

No GPU needed. No Ollama. No Docker required.

---

## QUICK START

### Step 1 — Open in VS Code
```bash
cd ccrepay
code .
```

### Step 2 — Create PostgreSQL Database

**Mac (Homebrew PostgreSQL):**
```bash
brew services start postgresql@15
psql postgres -c "CREATE USER ccuser WITH PASSWORD 'ccpass';"
psql postgres -c "CREATE DATABASE ccrepay OWNER ccuser;"
```

**Mac (Postgres.app):**
```bash
psql -d postgres -c "CREATE USER ccuser WITH PASSWORD 'ccpass';"
psql -d postgres -c "CREATE DATABASE ccrepay OWNER ccuser;"
```

**Linux:**
```bash
sudo -u postgres psql -c "CREATE USER ccuser WITH PASSWORD 'ccpass';"
sudo -u postgres psql -c "CREATE DATABASE ccrepay OWNER ccuser;"
```

**Windows:**
```bash
psql -U postgres -c "CREATE USER ccuser WITH PASSWORD 'ccpass';"
psql -U postgres -c "CREATE DATABASE ccrepay OWNER ccuser;"
```

### Step 3 — Add Your Groq API Key
```bash
cp .env.example .env
```
Open `.env` and replace the GROQ_API_KEY line:
```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```
Get your free key at: https://console.groq.com (takes 2 minutes)

### Step 4 — Create Virtual Environment & Install
```bash
python -m venv venv

# Mac/Linux:
source venv/bin/activate

# Windows:
venv\Scripts\activate

pip install -r requirements.txt
```

### Step 5 — Seed Database
```bash
python infra/scripts/seed_db.py
```

### Step 6 — Ingest Policy Documents
```bash
python infra/scripts/ingest_policies.py
```

### Step 7 — Train Fraud Model
```bash
python ml/training/train_fraud_model.py
```

### Step 8 — Start All Services

Open **3 separate terminals** (all with venv activated):

**Terminal 1 — Backend API:**
```bash
source venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Customer Portal:**
```bash
source venv/bin/activate
streamlit run frontend/customer/app.py --server.port 8501
```

**Terminal 3 — Employee Portal:**
```bash
source venv/bin/activate
streamlit run frontend/employee/app.py --server.port 8502
```

**OR on Mac/Linux — run everything at once:**
```bash
chmod +x start.sh
./start.sh
```

---

## URLs

| Service | URL |
|---------|-----|
| Customer Portal | http://localhost:8501 |
| Employee Portal | http://localhost:8502 |
| API Docs (Swagger) | http://localhost:8000/docs |

---

## Login Credentials (all passwords: password123)

### Customer Portal → http://localhost:8501
| Email | Name | Scenario |
|-------|------|---------|
| alice@example.com | Alice Johnson | ✅ Happy path — good balance |
| bob@example.com | Bob Smith | ❌ Insufficient funds in debit |
| carol@example.com | Carol Davies | ❌ Has frozen card |
| henry@example.com | Henry Patel | ⏳ Escalation scenario — overdue |
| liam@example.com | Liam Nguyen | ❌ Suspended debit account |
| karen@example.com | Karen Ashworth | ✅ Zero balance card |

### Employee Portal → http://localhost:8502
| Email | Role |
|-------|------|
| emp.sarah@mockbank.com | employee |
| emp.james@mockbank.com | fraud_analyst |
| policy@mockbank.com | policy_admin |

---

## Demo Scenarios

### 1. Happy Path (Approved ✅)
- Login: alice@example.com
- Select: VISA ****1234
- Amount: any (Barclays balance = £2,500)
- Result: Payment approved + receipt

### 2. Insufficient Funds (Rejected ❌)
- Login: bob@example.com
- Select: VISA ****9012 (balance £3,200)
- Amount: £3,200 full balance
- Debit: HSBC (only £150 available)
- Result: Rejected — insufficient funds

### 3. Frozen Card (Rejected ❌)
- Login: carol@example.com
- Select: Mastercard ****7890 (frozen)
- Result: Rejected — card is frozen

### 4. Escalation → Employee Approval ⏳
- Login: henry@example.com (overdue card, low debit balance)
- Submit large repayment → fraud agent flags it → escalated
- Switch to Employee Portal: emp.sarah@mockbank.com
- Go to Escalation Queue → Review evidence → Click Approve (green signal)
- Payment executes → receipt sent back to customer

### 5. Employee NLP Query (Step 5)
- Login: emp.james@mockbank.com → Customer Lookup
- Type: "How many days overdue is this customer?"
- Enter customer_id: u-cust-0008
- Groq converts to SQL → shows delinquency data

### 6. Policy RAG — Both Portals (Step 7)
- Either portal → Policy Assistant chat
- Ask: "What is the late payment fee?"
- Ask: "What interest rate applies to cash advances?"
- Ask: "Are there bank holidays this August?"
- Ask: "What happens if my payment fails twice?"
- Groq answers using your policy documents with source citation

---

## Troubleshooting

**GROQ_API_KEY error:**
```bash
# Make sure your .env has the real key (not the placeholder)
cat .env | grep GROQ
# Should show: GROQ_API_KEY=gsk_xxx... (not the example value)
```

**PostgreSQL connection refused on Mac:**
```bash
brew services start postgresql@15
# Then retry the CREATE USER / CREATE DATABASE commands
```

**Module not found:**
```bash
# Always activate venv first:
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows
```

**Port already in use:**
```bash
# Kill port 8000:
lsof -ti:8000 | xargs kill -9
# Kill port 8501:
lsof -ti:8501 | xargs kill -9
```

**ChromaDB / policy assistant not working:**
```bash
python infra/scripts/ingest_policies.py
```
