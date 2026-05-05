from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from backend.db.database import get_db
from backend.db.models import Escalation, RepaymentRequest, User
from backend.utils.auth import require_role
from backend.api.schemas.schemas import EscalationDecisionRequest
from backend.tools.audit_logger import log_event
from typing import List

router = APIRouter()

EMPLOYEE_ROLES = ["employee", "fraud_analyst", "sysadmin"]


@router.get("/queue")
def get_escalation_queue(
    user: dict = Depends(require_role(*EMPLOYEE_ROLES)),
    db: Session = Depends(get_db)
):
    """All pending escalations for employee dashboard."""
    escs = db.query(Escalation).filter(
        Escalation.tenant_id == user["tenant_id"],
        Escalation.employee_decision == "pending"
    ).order_by(Escalation.created_at.desc()).all()

    result = []
    for e in escs:
        rep = db.query(RepaymentRequest).filter(
            RepaymentRequest.repayment_id == e.repayment_id
        ).first()
        cust = db.query(User).filter(User.user_id == rep.customer_id).first() if rep else None
        result.append({
            "escalation_id": e.escalation_id,
            "repayment_id": e.repayment_id,
            "customer_name": cust.full_name if cust else "Unknown",
            "customer_email": cust.email if cust else "",
            "amount": float(rep.requested_amount) if rep else 0,
            "escalation_reason": e.escalation_reason,
            "agent_evidence": e.agent_evidence,
            "employee_decision": e.employee_decision,
            "created_at": str(e.created_at),
        })
    return result


@router.get("/all")
def get_all_escalations(
    user: dict = Depends(require_role(*EMPLOYEE_ROLES)),
    db: Session = Depends(get_db)
):
    """All escalations including resolved ones."""
    escs = db.query(Escalation).filter(
        Escalation.tenant_id == user["tenant_id"]
    ).order_by(Escalation.created_at.desc()).limit(50).all()

    result = []
    for e in escs:
        rep = db.query(RepaymentRequest).filter(
            RepaymentRequest.repayment_id == e.repayment_id
        ).first()
        cust = db.query(User).filter(User.user_id == rep.customer_id).first() if rep else None
        result.append({
            "escalation_id": e.escalation_id,
            "repayment_id": e.repayment_id,
            "customer_name": cust.full_name if cust else "Unknown",
            "amount": float(rep.requested_amount) if rep else 0,
            "escalation_reason": e.escalation_reason,
            "agent_evidence": e.agent_evidence,
            "employee_decision": e.employee_decision,
            "employee_notes": e.employee_notes,
            "created_at": str(e.created_at),
            "resolved_at": str(e.resolved_at) if e.resolved_at else None,
        })
    return result


@router.get("/repayments/all")
def get_all_repayments(
    user: dict = Depends(require_role(*EMPLOYEE_ROLES)),
    db: Session = Depends(get_db)
):
    """Employee view of all repayments with customer details."""
    reps = db.query(RepaymentRequest).filter(
        RepaymentRequest.tenant_id == user["tenant_id"]
    ).order_by(RepaymentRequest.submitted_at.desc()).limit(100).all()

    result = []
    for r in reps:
        cust = db.query(User).filter(User.user_id == r.customer_id).first()
        result.append({
            "repayment_id": r.repayment_id,
            "customer_name": cust.full_name if cust else "Unknown",
            "customer_email": cust.email if cust else "",
            "amount": float(r.requested_amount),
            "status": r.status,
            "fraud_score": float(r.fraud_score) if r.fraud_score else None,
            "fraud_risk_level": r.fraud_risk_level,
            "bank_match": r.bank_match,
            "debit_bank_name": r.debit_bank_name,
            "credit_bank_name": r.credit_bank_name,
            "delinquency_days": None,
            "decision_reason": r.decision_reason,
            "receipt_id": r.receipt_id,
            "submitted_at": str(r.submitted_at),
        })
    return result


@router.post("/{escalation_id}/decide")
def decide_escalation(
    escalation_id: str,
    payload: EscalationDecisionRequest,
    user: dict = Depends(require_role(*EMPLOYEE_ROLES)),
    db: Session = Depends(get_db)
):
    """Employee gives green/red signal on an escalated repayment."""
    esc = db.query(Escalation).filter(
        Escalation.escalation_id == escalation_id,
        Escalation.tenant_id == user["tenant_id"]
    ).first()
    if not esc:
        raise HTTPException(status_code=404, detail="Escalation not found")
    if esc.employee_decision != "pending":
        raise HTTPException(status_code=400, detail="Already decided")

    esc.employee_decision = payload.decision
    esc.employee_notes = payload.notes
    esc.fraud_feedback_label = payload.fraud_label
    esc.assigned_to = user["sub"]
    esc.resolved_at = func.now()

    # If approved, trigger payment agent
    if payload.decision == "approved":
        from backend.agents.payment_agent import run_payment_agent
        from backend.api.schemas.schemas import AgentState
        rep = db.query(RepaymentRequest).filter(
            RepaymentRequest.repayment_id == esc.repayment_id
        ).first()
        if rep:
            state = AgentState(
                correlation_id=rep.correlation_id,
                tenant_id=rep.tenant_id,
                customer_id=rep.customer_id,
                card_id=rep.card_id,
                repayment_amount=float(rep.requested_amount),
                debit_account_id=rep.debit_account_id,
                fraud_score=float(rep.fraud_score) if rep.fraud_score else 0.5,
                fraud_risk_level=rep.fraud_risk_level or "medium",
                verification_status="sufficient_funds",
                bank_match=rep.bank_match,
                debit_bank_name=rep.debit_bank_name,
                credit_issuing_bank=rep.credit_bank_name,
                metadata={
                    "repayment_id": rep.repayment_id,
                    "idempotency_key": f"EMP-{escalation_id}",
                    "employee_approved": True,
                }
            )
            final = run_payment_agent(state)
            db.query(RepaymentRequest).filter(
                RepaymentRequest.repayment_id == esc.repayment_id
            ).update({
                "status": final.decision or "approved",
                "receipt_id": final.receipt_id,
                "decision_reason": f"Employee approved: {payload.notes}. {final.decision_reason or ''}",
                "decided_at": func.now(),
            })
    else:
        db.query(RepaymentRequest).filter(
            RepaymentRequest.repayment_id == esc.repayment_id
        ).update({
            "status": "rejected",
            "decision_reason": f"Employee rejected: {payload.notes}",
            "decided_at": func.now(),
        })

    db.commit()

    log_event(
        correlation_id=str(escalation_id),
        tenant_id=user["tenant_id"],
        actor_type="employee",
        actor_id=user["sub"],
        event_type=f"employee_decision_{payload.decision}",
        payload={"escalation_id": escalation_id, "notes": payload.notes, "fraud_label": payload.fraud_label},
        repayment_id=esc.repayment_id,
    )

    return {"message": f"Escalation {payload.decision}", "escalation_id": escalation_id}
