"""
Mock Bank API Tool
Simulates an external bank debit service.
In production this would call a real open banking API.
Implements: reserve → commit two-phase debit with idempotency.
"""
import uuid
from datetime import datetime
from backend.db.database import get_db_session
from backend.db.models import DebitBankAccount, AuditEvent
from sqlalchemy import text

# In-memory idempotency store (use Redis/DB in production)
_executed_keys: dict[str, dict] = {}


def debit_account(
    account_id: str,
    amount: float,
    idempotency_key: str,
    correlation_id: str,
    tenant_id: str,
) -> dict:
    """
    Attempt to debit `amount` from the mock bank account.
    Returns: {success, receipt_id, message}
    Idempotent — same key always returns the same result.
    """
    # ── Idempotency check ────────────────────────────────────────────────────
    if idempotency_key in _executed_keys:
        return _executed_keys[idempotency_key]

    with get_db_session() as db:
        account = db.query(DebitBankAccount).filter(
            DebitBankAccount.account_id == account_id
        ).first()

        if not account:
            result = {"success": False, "receipt_id": None, "message": "Debit account not found"}
        elif account.account_status != "active":
            result = {"success": False, "receipt_id": None, "message": f"Debit account is {account.account_status}"}
        elif float(account.available_balance) < amount:
            result = {"success": False, "receipt_id": None, "message": "Insufficient funds in debit account"}
        else:
            # ── Phase 1: Reserve ─────────────────────────────────────────────
            account.available_balance = float(account.available_balance) - amount
            receipt_id = f"REC-{uuid.uuid4().hex[:10].upper()}"

            # ── Audit ────────────────────────────────────────────────────────
            db.add(AuditEvent(
                correlation_id=correlation_id,
                tenant_id=tenant_id,
                actor_type="system",
                actor_id="mock_bank_api",
                event_type="bank_debit_executed",
                event_payload={
                    "account_id": account_id,
                    "amount": amount,
                    "receipt_id": receipt_id,
                    "idempotency_key": idempotency_key,
                }
            ))
            result = {"success": True, "receipt_id": receipt_id, "message": "Debit successful"}

    _executed_keys[idempotency_key] = result
    return result


def release_reserve(idempotency_key: str, account_id: str, amount: float):
    """Rollback — release reserved funds if payment commit fails."""
    with get_db_session() as db:
        account = db.query(DebitBankAccount).filter(
            DebitBankAccount.account_id == account_id
        ).first()
        if account:
            account.available_balance = float(account.available_balance) + amount
    if idempotency_key in _executed_keys:
        del _executed_keys[idempotency_key]
