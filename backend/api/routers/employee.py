from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.db.models import RepaymentRequest, Escalation, AuditEvent
from backend.utils.auth import require_role
from backend.tools.sql_tools import safe_query
from backend.agents.nlp_sql_agent import run_nlp_sql_agent
from backend.agents.orchestrator import run_workflow
from backend.agents.payment_agent import run_payment_agent
from backend.api.schemas.agent_state import AgentState, NLPSQLQuery
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()

class EmployeeDecision(BaseModel):
    decision: str   # approved | rejected
    notes: str = ""
    fraud_label: int = 0  # 0=legit 1=fraud

@router.get("/queue")
def escalation_queue(user=Depends(require_role("employee","fraud_analyst","sysadmin")), db: Session = Depends(get_db)):
    rows = safe_query("get_pending_repayments", {"tenant_id": user.tenant_id})
    return rows

@router.get("/escalations")
def get_escalations(user=Depends(require_role("employee","fraud_analyst","sysadmin")), db: Session = Depends(get_db)):
    escs = db.query(Escalation).filter(
        Escalation.tenant_id == user.tenant_id,
        Escalation.employee_decision == "pending"
    ).order_by(Escalation.created_at.desc()).all()
    result = []
    for e in escs:
        rep = db.query(RepaymentRequest).filter(RepaymentRequest.repayment_id == e.repayment_id).first()
        result.append({
            "escalation_id":    e.escalation_id,
            "repayment_id":     e.repayment_id,
            "escalation_reason":e.escalation_reason,
            "agent_evidence":   e.agent_evidence,
            "created_at":       str(e.created_at),
            "repayment":        {
                "amount":       float(rep.requested_amount) if rep else 0,
                "customer_id":  rep.customer_id if rep else "",
                "card_id":      rep.card_id if rep else "",
                "fraud_score":  float(rep.fraud_score) if rep and rep.fraud_score else 0,
                "fraud_risk":   rep.fraud_risk_level if rep else "",
                "submitted_at": str(rep.submitted_at) if rep else "",
            } if rep else {}
        })
    return result

@router.post("/escalations/{escalation_id}/decide")
def decide_escalation(
    escalation_id: str,
    body: EmployeeDecision,
    user=Depends(require_role("employee","fraud_analyst","sysadmin")),
    db: Session = Depends(get_db)
):
    esc = db.query(Escalation).filter(Escalation.escalation_id == escalation_id).first()
    if not esc:
        raise HTTPException(status_code=404, detail="Escalation not found")

    rep = db.query(RepaymentRequest).filter(RepaymentRequest.repayment_id == esc.repayment_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Repayment not found")

    esc.employee_decision    = body.decision
    esc.employee_notes       = body.notes
    esc.fraud_feedback_label = body.fraud_label
    esc.resolved_at          = datetime.utcnow()

    if body.decision == "approved":
        # Run payment agent with green signal
        state = AgentState(
            correlation_id   = rep.correlation_id,
            customer_id      = rep.customer_id,
            tenant_id        = rep.tenant_id,
            card_id          = rep.card_id,
            debit_account_id = rep.debit_account_id,
            repayment_amount = float(rep.requested_amount),
            repayment_id     = rep.repayment_id,
            fraud_risk_level = rep.fraud_risk_level,
            verification_status = rep.verification_status or "sufficient_funds",
        )
        final = run_payment_agent(state, employee_approved=True)
        rep.status         = "approved"
        rep.receipt_id     = final.receipt_id
        rep.employee_decision = "approved"
        rep.employee_notes    = body.notes
        rep.decided_at     = datetime.utcnow()
    else:
        rep.status            = "rejected"
        rep.employee_decision = "rejected"
        rep.employee_notes    = body.notes
        rep.decided_at        = datetime.utcnow()

    db.commit()
    return {"message": f"Escalation {body.decision}", "receipt_id": rep.receipt_id}

@router.post("/nlp-query")
def nlp_query(
    body: NLPSQLQuery,
    user=Depends(require_role("employee","fraud_analyst","sysadmin")),
    db: Session = Depends(get_db)
):
    context = {
        "tenant_id": user.tenant_id,
        "customer_id": body.customer_id or "",
    }
    result = run_nlp_sql_agent(body.question, context)
    return result
