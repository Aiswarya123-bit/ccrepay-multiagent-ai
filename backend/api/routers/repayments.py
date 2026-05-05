from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.db.models import RepaymentRequest, CreditCard, DebitBankAccount, Escalation
from backend.utils.auth import get_current_user, require_role
from backend.api.schemas.agent_state import RepaymentRequest as RepayReq, AgentState
from backend.agents.orchestrator import run_workflow
from backend.tools.sql_tools import safe_query
from datetime import datetime
import uuid

router = APIRouter()

@router.get("/my-cards")
def my_cards(user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    cards = safe_query("get_customer_cards", {"customer_id": user.user_id, "tenant_id": user.tenant_id})
    return cards

@router.get("/my-debit-accounts")
def my_debit_accounts(user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    accounts = safe_query("get_customer_debit_accounts", {"customer_id": user.user_id, "tenant_id": user.tenant_id})
    return accounts

@router.post("/submit")
def submit_repayment(req: RepayReq, user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    idempotency_key = req.idempotency_key or f"IK-{uuid.uuid4()}"

    # Check duplicate
    existing = db.query(RepaymentRequest).filter(
        RepaymentRequest.idempotency_key == idempotency_key
    ).first()
    if existing:
        return {"repayment_id": existing.repayment_id, "status": existing.status,
                "receipt_id": existing.receipt_id, "message": "Duplicate request - returning existing result"}

    correlation_id = str(uuid.uuid4())
    repayment_id   = str(uuid.uuid4())

    # Create pending record first
    repayment = RepaymentRequest(
        repayment_id     = repayment_id,
        correlation_id   = correlation_id,
        tenant_id        = user.tenant_id,
        customer_id      = user.user_id,
        card_id          = req.card_id,
        debit_account_id = req.debit_account_id,
        requested_amount = req.amount,
        idempotency_key  = idempotency_key,
        status           = "pending",
    )
    db.add(repayment)
    db.commit()

    # Build agent state
    state = AgentState(
        correlation_id   = correlation_id,
        actor_type       = "customer",
        customer_id      = user.user_id,
        tenant_id        = user.tenant_id,
        card_id          = req.card_id,
        debit_account_id = req.debit_account_id,
        repayment_amount = req.amount,
        repayment_id     = repayment_id,
    )

    # Run workflow
    final_state = run_workflow(state)

    # Persist result
    repayment.status         = final_state.decision or "pending"
    repayment.fraud_score    = final_state.fraud_score
    repayment.fraud_risk_level = final_state.fraud_risk_level
    repayment.fraud_reason_codes = final_state.fraud_reason_codes
    repayment.verification_status = final_state.verification_status
    repayment.decision_reason = final_state.decision_reason
    repayment.receipt_id     = final_state.receipt_id
    repayment.decided_at     = datetime.utcnow() if final_state.decision in ("approve","reject") else None
    db.commit()

    # Create escalation if needed
    if final_state.decision == "escalate":
        esc = Escalation(
            repayment_id     = repayment_id,
            tenant_id        = user.tenant_id,
            escalation_reason= final_state.decision_reason,
            agent_evidence   = {
                "fraud_score": final_state.fraud_score,
                "fraud_risk": final_state.fraud_risk_level,
                "fraud_reasons": final_state.fraud_reason_codes,
                "verification": final_state.verification_status,
                "balance": final_state.available_balance,
                "bank_name": final_state.bank_name,
                "delinquency_days": final_state.delinquency_days,
            }
        )
        db.add(esc)
        db.commit()

    return {
        "repayment_id":    repayment_id,
        "status":          final_state.decision,
        "fraud_score":     final_state.fraud_score,
        "fraud_risk":      final_state.fraud_risk_level,
        "receipt_id":      final_state.receipt_id,
        "decision_reason": final_state.decision_reason,
        "bank_name":       final_state.bank_name,
        "delinquency_days": final_state.delinquency_days,
    }

@router.get("/history")
def repayment_history(user=Depends(require_role("customer")), db: Session = Depends(get_db)):
    rows = safe_query("get_repayment_history", {"customer_id": user.user_id, "tenant_id": user.tenant_id})
    return rows
