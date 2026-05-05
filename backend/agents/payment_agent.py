"""
Agent 3 – Payment Decision & Execution Agent
Only fires when: fraud_risk != high AND verification == sufficient_funds
AND (risk is low OR employee_approved=True for medium risk).
"""
import uuid
from datetime import datetime
from backend.api.schemas.agent_state import AgentState


def _mock_bank_debit(account_id: str, amount: float, idempotency_key: str) -> dict:
    """
    Simulates external bank API call.
    In production: replace with real httpx POST to bank API.
    """
    receipt_id = f"REC-{idempotency_key[-8:].upper()}"
    return {"success": True, "receipt_id": receipt_id, "amount_debited": amount}


def run_payment_agent(
    state: AgentState,
    employee_approved: bool = False
) -> AgentState:

    # Safety gate 1: High risk never reaches payment
    if state.fraud_risk_level == "high":
        state.decision        = "escalate"
        state.decision_reason = "High fraud risk. Requires employee review before processing."
        return state

    # Safety gate 2: Medium risk needs employee green signal
    if state.fraud_risk_level == "medium" and not employee_approved:
        state.decision        = "escalate"
        state.decision_reason = "Medium fraud risk. Awaiting employee approval."
        return state

    # Safety gate 3: Must have sufficient funds verified
    if state.verification_status != "sufficient_funds":
        state.decision        = "reject"
        state.decision_reason = f"Cannot process: {state.verification_status}"
        return state

    idempotency_key = f"IK-{state.correlation_id}"

    try:
        from backend.db.database import SessionLocal
        from backend.db.models import RepaymentRequest, DebitBankAccount, CreditCard
        from sqlalchemy import update

        db = SessionLocal()
        try:
            # Idempotency check — return same result if already processed
            existing = db.query(RepaymentRequest).filter(
                RepaymentRequest.idempotency_key == idempotency_key,
                RepaymentRequest.status == "approved"
            ).first()
            if existing:
                state.decision        = "approve"
                state.receipt_id      = existing.receipt_id
                state.decision_reason = "Idempotent: payment already processed successfully."
                return state

            # Execute mock bank debit
            result = _mock_bank_debit(
                state.debit_account_id,
                state.repayment_amount,
                idempotency_key
            )

            # Deduct from debit account balance
            db.execute(
                update(DebitBankAccount)
                .where(DebitBankAccount.account_id == state.debit_account_id)
                .values(
                    available_balance=DebitBankAccount.available_balance - state.repayment_amount,
                    last_verified_at=datetime.utcnow()
                )
            )

            # Reduce credit card balance
            db.execute(
                update(CreditCard)
                .where(CreditCard.card_id == state.card_id)
                .values(current_balance=CreditCard.current_balance - state.repayment_amount)
            )

            # Update repayment record status
            db.execute(
                update(RepaymentRequest)
                .where(RepaymentRequest.repayment_id == state.repayment_id)
                .values(
                    status          = "approved",
                    receipt_id      = result["receipt_id"],
                    decided_at      = datetime.utcnow(),
                    decision_reason = "Payment processed successfully."
                )
            )
            db.commit()

            state.decision        = "approve"
            state.receipt_id      = result["receipt_id"]
            state.decision_reason = "Payment processed and debited successfully."

            state.audit_events.append({
                "event_type": "payment_approved",
                "actor_id":   "payment_agent_v1",
                "payload": {
                    "receipt_id":      state.receipt_id,
                    "amount_debited":  state.repayment_amount,
                    "idempotency_key": idempotency_key,
                }
            })

        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()

    except Exception as e:
        state.decision        = "reject"
        state.decision_reason = f"Payment execution failed: {str(e)}"

    return state