from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from decimal import Decimal
import uuid


# ─── Auth ────────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str
    portal: str  # "customer" | "employee"

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: str
    full_name: str


# ─── Cards ───────────────────────────────────────────────────────────────────
class CreditCardOut(BaseModel):
    card_id: str
    card_pan_masked: str
    card_network: str
    issuing_bank: str
    credit_limit: float
    current_balance: float
    minimum_payment_due: float
    payment_due_date: str
    delinquency_days: int
    status: str

    class Config:
        from_attributes = True


class DebitAccountOut(BaseModel):
    account_id: str
    bank_ref: str
    bank_name: str
    account_holder: str
    available_balance: float
    account_status: str
    currency: str

    class Config:
        from_attributes = True


# ─── Repayment ────────────────────────────────────────────────────────────────
class RepaymentSubmitRequest(BaseModel):
    card_id: str
    debit_account_id: str
    amount: float
    idempotency_key: Optional[str] = None   # auto-generated if not provided


class RepaymentStatusOut(BaseModel):
    repayment_id: str
    status: str
    fraud_score: Optional[float]
    fraud_risk_level: Optional[str]
    decision_reason: Optional[str]
    receipt_id: Optional[str]
    submitted_at: str
    decided_at: Optional[str]
    bank_match: Optional[bool]
    debit_bank_name: Optional[str]
    credit_bank_name: Optional[str]

    class Config:
        from_attributes = True


# ─── Agent State ─────────────────────────────────────────────────────────────
class AgentState(BaseModel):
    correlation_id: str = str(uuid.uuid4())
    tenant_id: str = ""
    actor_type: str = "customer"
    customer_id: str = ""
    card_id: str = ""
    repayment_amount: float = 0.0
    debit_account_id: str = ""

    # fraud
    fraud_score: Optional[float] = None
    fraud_risk_level: Optional[str] = None
    fraud_reason_codes: List[str] = []

    # verification
    verification_status: Optional[str] = None   # sufficient_funds | insufficient_funds | card_invalid | bank_mismatch
    available_balance: Optional[float] = None
    bank_match: Optional[bool] = None
    debit_bank_name: Optional[str] = None
    credit_issuing_bank: Optional[str] = None
    delinquency_days: Optional[int] = None

    # decision
    decision: Optional[str] = None             # approve | reject | escalate
    receipt_id: Optional[str] = None
    decision_reason: Optional[str] = None

    # rag
    rag_context_ids: List[str] = []
    confidence: float = 0.0

    # audit trail
    audit_events: List[dict] = []
    metadata: dict = {}


# ─── Escalation ──────────────────────────────────────────────────────────────
class EscalationOut(BaseModel):
    escalation_id: str
    repayment_id: str
    escalation_reason: str
    agent_evidence: Optional[Any]
    employee_decision: str
    employee_notes: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


class EscalationDecisionRequest(BaseModel):
    decision: str      # "approved" | "rejected"
    notes: Optional[str] = ""
    fraud_label: Optional[int] = None  # 0 or 1


# ─── Policy RAG ──────────────────────────────────────────────────────────────
class PolicyQuestionRequest(BaseModel):
    question: str
    context: Optional[str] = ""   # optional repayment context

class PolicyAnswerOut(BaseModel):
    answer: str
    sources: List[str]
    confidence: float


# ─── NLP → SQL (employee tool) ───────────────────────────────────────────────
class NLPQueryRequest(BaseModel):
    question: str    # e.g. "Check if Alice's HSBC debit card matches her Amex credit card"

class NLPQueryOut(BaseModel):
    question: str
    generated_sql: str
    result: Any
    explanation: str
