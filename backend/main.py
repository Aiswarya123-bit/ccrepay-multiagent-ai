from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routers import auth, repayments, employee, policy, debug
from backend.db.database import engine
from backend.db import models
import os

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Credit Card Repayment Multi-Agent AI",
    description="4-agent AI system: Fraud · Verification · Payment · RAG Policy",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,        prefix="/auth",        tags=["Auth"])
app.include_router(repayments.router,  prefix="/repayments",  tags=["Repayments"])
app.include_router(employee.router,    prefix="/employee",    tags=["Employee"])
app.include_router(policy.router,      prefix="/policy",      tags=["Policy RAG"])
app.include_router(debug.router,       prefix="/debug",       tags=["Monitoring"])

@app.get("/health")
def health():
    return {"status": "ok", "service": "CC Repayment AI", "version": "1.0.0"}