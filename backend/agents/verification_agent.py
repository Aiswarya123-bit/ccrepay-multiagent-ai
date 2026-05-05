"""
Agent 2 – Verification Agent
Verifies: card ownership, card status, debit bank account, sufficient funds,
delinquency days. Uses safe parameterized SQL only.
"""
from backend.api.schemas.agent_state import AgentState
from backend.tools.sql_tools import safe_query_one, safe_query


def run_verification_agent(state: AgentState) -> AgentState:
    tenant = state.tenant_id

    # ── Step 1: Verify card belongs to customer and is active ──────────────
    card = safe_query_one("get_customer_card", {
        "customer_id": state.customer_id,
        "card_id":     state.card_id,
        "tenant_id":   tenant,
    })

    if not card:
        state.verification_status = "card_not_found"
        state.decision            = "reject"
        state.decision_reason     = "Credit card not found or does not belong to your account."
        return state

    if str(card.get("status","")) != "active":
        state.verification_status = "card_not_active"
        state.decision            = "reject"
        state.decision_reason     = f"Card is {card.get('status','invalid')}. Only active cards can be used."
        return state

    # ── Step 2: Verify debit account belongs to customer ───────────────────
    debit = safe_query_one("get_debit_account", {
        "account_id":  state.debit_account_id,
        "customer_id": state.customer_id,
        "tenant_id":   tenant,
    })

    if not debit:
        state.verification_status = "debit_account_not_found"
        state.decision            = "reject"
        state.decision_reason     = "Debit account not found or does not belong to your account."
        return state

    if str(debit.get("account_status","")) != "active":
        state.verification_status = "debit_account_suspended"
        state.decision            = "reject"
        state.decision_reason     = f"Debit account is {debit.get('account_status','suspended')}."
        return state

    state.bank_name      = str(debit.get("bank_name",""))
    state.account_holder = str(debit.get("account_holder",""))
    state.available_balance = float(debit.get("available_balance", 0))

    # ── Step 3: Delinquency check ───────────────────────────────────────────
    try:
        delinquency_rows = safe_query("get_delinquency_info", {
            "customer_id": state.customer_id,
            "tenant_id":   tenant,
        })
        max_overdue = 0
        for row in delinquency_rows:
            if row.get("card_id") == state.card_id:
                days = row.get("days_overdue")
                if days is not None:
                    max_overdue = max(max_overdue, int(days))
        state.delinquency_days = max(0, max_overdue)
    except Exception:
        state.delinquency_days = 0

    # ── Step 4: Sufficient funds check ─────────────────────────────────────
    if state.available_balance < state.repayment_amount:
        state.verification_status = "insufficient_funds"
        state.decision            = "reject"
        state.decision_reason     = (
            f"Insufficient funds. "
            f"Available: £{state.available_balance:,.2f}, "
            f"Required: £{state.repayment_amount:,.2f}."
        )
        return state

    state.verification_status = "sufficient_funds"
    state.audit_events.append({
        "event_type": "verification_passed",
        "actor_id":   "verification_agent_v1",
        "payload": {
            "status":           state.verification_status,
            "available_balance":state.available_balance,
            "bank_name":        state.bank_name,
            "delinquency_days": state.delinquency_days,
        }
    })
    return state