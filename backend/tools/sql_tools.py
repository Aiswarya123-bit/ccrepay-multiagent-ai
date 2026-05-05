"""
SQL Safety Layer – ONLY parameterized SELECT templates allowed.
No raw SQL ever reaches the DB from agent/LLM input.
"""
from sqlalchemy import text
from backend.db.database import get_db_session

BLOCKLIST = ["DROP","DELETE","UPDATE","INSERT","ALTER","COPY","EXEC","TRUNCATE",";--","/*","*/","XP_","UNION"]

ALLOWED_TEMPLATES = {
    "get_customer_card": """
        SELECT c.card_id, c.card_pan_masked, c.card_type, c.credit_limit,
               c.current_balance, c.minimum_payment_due, c.payment_due_date,
               c.status, u.full_name, u.email
        FROM credit_cards c
        JOIN users u ON u.user_id = c.customer_id
        WHERE c.customer_id = :customer_id
          AND c.card_id = :card_id
          AND c.tenant_id = :tenant_id
        LIMIT 1
    """,
    "get_debit_account": """
        SELECT d.account_id, d.bank_ref, d.bank_name, d.account_holder,
               d.available_balance, d.account_status, d.currency
        FROM debit_bank_accounts d
        WHERE d.account_id = :account_id
          AND d.customer_id = :customer_id
          AND d.tenant_id = :tenant_id
        LIMIT 1
    """,
    "get_customer_debit_accounts": """
        SELECT d.account_id, d.bank_name, d.bank_ref, d.account_holder,
               d.available_balance, d.account_status, d.currency
        FROM debit_bank_accounts d
        WHERE d.customer_id = :customer_id
          AND d.tenant_id = :tenant_id
          AND d.account_status = 'active'
    """,
    "get_customer_cards": """
        SELECT c.card_id, c.card_pan_masked, c.card_type, c.credit_limit,
               c.current_balance, c.minimum_payment_due, c.payment_due_date, c.status
        FROM credit_cards c
        WHERE c.customer_id = :customer_id
          AND c.tenant_id = :tenant_id
    """,
    "get_repayment_history": """
        SELECT r.repayment_id, r.requested_amount, r.status,
               r.fraud_risk_level, r.submitted_at, r.decided_at
        FROM repayment_requests r
        WHERE r.customer_id = :customer_id
          AND r.tenant_id = :tenant_id
        ORDER BY r.submitted_at DESC
        LIMIT 10
    """,
    "get_delinquency_info": """
        SELECT c.card_id, c.card_pan_masked, c.card_type,
               c.current_balance, c.minimum_payment_due,
               c.payment_due_date,
               (CURRENT_DATE - c.payment_due_date) AS days_overdue
        FROM credit_cards c
        WHERE c.customer_id = :customer_id
          AND c.tenant_id = :tenant_id
          AND c.status = 'active'
    """,
    "get_pending_repayments": """
        SELECT r.repayment_id, r.correlation_id, r.requested_amount,
               r.status, r.fraud_score, r.fraud_risk_level,
               r.submitted_at, u.full_name, u.email,
               c.card_pan_masked, c.card_type,
               d.bank_name, d.bank_ref
        FROM repayment_requests r
        JOIN users u ON u.user_id = r.customer_id
        JOIN credit_cards c ON c.card_id = r.card_id
        JOIN debit_bank_accounts d ON d.account_id = r.debit_account_id
        WHERE r.tenant_id = :tenant_id
          AND r.status IN ('pending','escalated')
        ORDER BY r.submitted_at DESC
    """,
}

def _check_blocklist(value: str):
    up = str(value).upper()
    for word in BLOCKLIST:
        if word in up:
            raise ValueError(f"Blocked token '{word}' detected in query params")

def safe_query(template_name: str, params: dict) -> list:
    if template_name not in ALLOWED_TEMPLATES:
        raise ValueError(f"Template '{template_name}' not in allowlist")
    for v in params.values():
        _check_blocklist(v)
    with get_db_session() as db:
        result = db.execute(text(ALLOWED_TEMPLATES[template_name]), params)
        return [dict(row) for row in result.mappings().all()]

def safe_query_one(template_name: str, params: dict) -> dict | None:
    rows = safe_query(template_name, params)
    return rows[0] if rows else None
