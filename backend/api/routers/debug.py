"""
Debug & Monitoring endpoints — only active in development.
GET /debug/health    — full system health check
GET /debug/stats     — agent run stats from audit_events table
GET /debug/recent    — last 10 agent runs
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.db.database import get_db
from backend.utils.monitoring import get_system_stats
import os

router = APIRouter()
IS_DEV = os.getenv("ENVIRONMENT", "development") != "production"

@router.get("/health")
def full_health():
    """Detailed health check — DB, ChromaDB, Groq, tracing."""
    return get_system_stats()

@router.get("/stats")
def agent_stats(db: Session = Depends(get_db)):
    """Aggregated stats from audit_events table."""
    try:
        rows = db.execute(text("""
            SELECT
                event_type,
                COUNT(*)                                    AS total_runs,
                COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '1 hour') AS last_hour,
                MAX(created_at)                             AS last_run
            FROM audit_events
            GROUP BY event_type
            ORDER BY total_runs DESC
        """)).mappings().all()
        return {"agent_stats": [dict(r) for r in rows]}
    except Exception as e:
        return {"error": str(e)}

@router.get("/recent")
def recent_runs(db: Session = Depends(get_db)):
    """Last 20 agent events with full payload."""
    try:
        rows = db.execute(text("""
            SELECT event_id, correlation_id, actor_type, actor_id,
                   event_type, event_payload, created_at
            FROM audit_events
            ORDER BY created_at DESC
            LIMIT 20
        """)).mappings().all()
        return {"recent_events": [dict(r) for r in rows]}
    except Exception as e:
        return {"error": str(e)}

@router.get("/repayments")
def recent_repayments(db: Session = Depends(get_db)):
    """Last 20 repayments with fraud scores and decisions."""
    try:
        rows = db.execute(text("""
            SELECT r.repayment_id, r.requested_amount, r.status,
                   r.fraud_score, r.fraud_risk_level, r.fraud_reason_codes,
                   r.verification_status, r.decision_reason,
                   r.receipt_id, r.submitted_at, r.decided_at,
                   u.full_name, u.email
            FROM repayment_requests r
            JOIN users u ON u.user_id = r.customer_id
            ORDER BY r.submitted_at DESC
            LIMIT 20
        """)).mappings().all()
        return {"repayments": [dict(r) for r in rows]}
    except Exception as e:
        return {"error": str(e)}

@router.get("/fraud-scores")
def fraud_score_distribution(db: Session = Depends(get_db)):
    """Fraud score distribution for model monitoring."""
    try:
        rows = db.execute(text("""
            SELECT
                CASE
                    WHEN fraud_score < 0.35 THEN 'low'
                    WHEN fraud_score < 0.70 THEN 'medium'
                    ELSE 'high'
                END AS risk_band,
                COUNT(*) AS count,
                ROUND(AVG(fraud_score)::numeric, 3) AS avg_score,
                ROUND(MIN(fraud_score)::numeric, 3) AS min_score,
                ROUND(MAX(fraud_score)::numeric, 3) AS max_score
            FROM repayment_requests
            WHERE fraud_score IS NOT NULL
            GROUP BY risk_band
            ORDER BY avg_score
        """)).mappings().all()
        return {"fraud_distribution": [dict(r) for r in rows]}
    except Exception as e:
        return {"error": str(e)}