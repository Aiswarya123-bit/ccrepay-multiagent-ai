from pydantic import BaseModel
from typing import Optional, List
import uuid

class AgentState(BaseModel):
    correlation_id: str = str(uuid.uuid4())
    actor_type: str = "customer"
    customer_id: str = ""
    tenant_id: str = ""
    card_id: str = ""
    repayment_amount: float = 0.0
    debit_account_id: str = ""
    repayment_id: str = ""
    # Fraud agent outputs
    fraud_score: Optional[float] = None
    fraud_risk_level: Optional[str] = None
    fraud_reason_codes: List[str] = []
    # Verification agent outputs
    verification_status: Optional[str] = None
    available_balance: Optional[float] = None
    bank_name: Optional[str] = None
    account_holder: Optional[str] = None
    delinquency_days: Optional[int] = None
    debit_bank_matches_credit: Optional[bool] = None
    # Payment agent outputs
    decision: Optional[str] = None   # approve|reject|escalate
    receipt_id: Optional[str] = None
    decision_reason: Optional[str] = None
    # Metadata
    confidence: float = 0.0
    audit_events: List[dict] = []

class RepaymentRequest(BaseModel):
    card_id: str
    debit_account_id: str
    amount: float
    idempotency_key: Optional[str] = None

class LoginRequest(BaseModel):
    email: str
    password: str

class PolicyQuestion(BaseModel):
    question: str
    context: Optional[str] = None

class NLPSQLQuery(BaseModel):
    question: str
    customer_id: Optional[str] = None
