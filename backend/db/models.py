from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, DECIMAL, Integer, Text, JSON, Date, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.db.database import Base
from datetime import datetime
import uuid

def gen_uuid():
    return str(uuid.uuid4())

class Tenant(Base):
    __tablename__ = "tenants"
    tenant_id     = Column(String, primary_key=True, default=gen_uuid)
    tenant_name   = Column(String(100), nullable=False, unique=True)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    user_id       = Column(String, primary_key=True, default=gen_uuid)
    tenant_id     = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    email         = Column(String(200), nullable=False, unique=True)
    password_hash = Column(Text, nullable=False)
    role          = Column(String(30), nullable=False)   # customer | employee | fraud_analyst | policy_admin | sysadmin
    full_name     = Column(String(150), nullable=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
    last_login_at = Column(DateTime, nullable=True)
    credit_cards  = relationship("CreditCard", back_populates="customer")
    debit_accounts= relationship("DebitBankAccount", back_populates="customer")

class CreditCard(Base):
    __tablename__ = "credit_cards"
    card_id            = Column(String, primary_key=True, default=gen_uuid)
    tenant_id          = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    customer_id        = Column(String, ForeignKey("users.user_id"), nullable=False)
    card_pan_masked    = Column(String(20), nullable=False)    # e.g. ****1234
    card_number_last4  = Column(String(4), nullable=False)
    card_type          = Column(String(30), nullable=False)    # VISA | Mastercard | Amex
    credit_limit       = Column(DECIMAL(12, 2), nullable=False)
    current_balance    = Column(DECIMAL(12, 2), default=0)
    minimum_payment_due= Column(DECIMAL(12, 2), default=0)
    payment_due_date   = Column(Date, nullable=False)
    status             = Column(String(20), default="active")  # active | frozen | cancelled
    created_at         = Column(DateTime, default=datetime.utcnow)
    customer           = relationship("User", back_populates="credit_cards")

class DebitBankAccount(Base):
    __tablename__ = "debit_bank_accounts"
    account_id        = Column(String, primary_key=True, default=gen_uuid)
    tenant_id         = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    customer_id       = Column(String, ForeignKey("users.user_id"), nullable=False)
    bank_ref          = Column(String(50), nullable=False, unique=True)
    bank_name         = Column(String(100), nullable=False)
    account_holder    = Column(String(150), nullable=False)
    available_balance = Column(DECIMAL(12, 2), nullable=False)
    account_status    = Column(String(20), default="active")   # active | suspended | closed
    currency          = Column(String(3), default="GBP")
    last_verified_at  = Column(DateTime, nullable=True)
    customer          = relationship("User", back_populates="debit_accounts")

class RepaymentRequest(Base):
    __tablename__ = "repayment_requests"
    repayment_id      = Column(String, primary_key=True, default=gen_uuid)
    correlation_id    = Column(String, nullable=False, unique=True, default=gen_uuid)
    tenant_id         = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    customer_id       = Column(String, ForeignKey("users.user_id"), nullable=False)
    card_id           = Column(String, ForeignKey("credit_cards.card_id"), nullable=False)
    debit_account_id  = Column(String, ForeignKey("debit_bank_accounts.account_id"), nullable=False)
    requested_amount  = Column(DECIMAL(12, 2), nullable=False)
    idempotency_key   = Column(String(100), nullable=False, unique=True)
    status            = Column(String(30), default="pending")  # pending|approved|rejected|escalated|rolled_back
    fraud_score       = Column(DECIMAL(4, 3), nullable=True)
    fraud_risk_level  = Column(String(10), nullable=True)      # low|medium|high
    fraud_reason_codes= Column(JSON, default=list)
    verification_status = Column(String(30), nullable=True)
    decision_reason   = Column(Text, nullable=True)
    receipt_id        = Column(String(50), nullable=True)
    employee_decision = Column(String(20), nullable=True)      # approved|rejected by employee
    employee_notes    = Column(Text, nullable=True)
    submitted_at      = Column(DateTime, default=datetime.utcnow)
    decided_at        = Column(DateTime, nullable=True)

class FraudFeature(Base):
    __tablename__ = "fraud_features"
    feature_id                = Column(String, primary_key=True, default=gen_uuid)
    repayment_id              = Column(String, nullable=False)   # no FK — training data only
    customer_id               = Column(String, nullable=False)   # no FK — training data only
    amount_requested          = Column(DECIMAL(12, 2))
    avg_repayment_30d         = Column(DECIMAL(12, 2))
    amount_vs_avg_ratio       = Column(DECIMAL(6, 3))
    attempts_last_1h          = Column(Integer, default=1)
    attempts_last_24h         = Column(Integer, default=1)
    days_since_last_repayment = Column(Integer, default=30)
    is_new_device             = Column(Boolean, default=False)
    is_new_debit_account      = Column(Boolean, default=False)
    hour_of_day               = Column(Integer)
    is_weekend                = Column(Boolean, default=False)
    card_utilisation_pct      = Column(DECIMAL(5, 2))
    fraud_label               = Column(Integer, default=0)     # 0=legit 1=fraud
    created_at                = Column(DateTime, default=datetime.utcnow)

class AuditEvent(Base):
    __tablename__ = "audit_events"
    event_id       = Column(String, primary_key=True, default=gen_uuid)
    correlation_id = Column(String, nullable=False)
    tenant_id      = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    repayment_id   = Column(String, nullable=True)
    actor_type     = Column(String(20))   # customer|employee|agent|system
    actor_id       = Column(String(100))
    event_type     = Column(String(60))   # fraud_scored|payment_approved|sql_blocked etc.
    event_payload  = Column(JSON, default=dict)
    created_at     = Column(DateTime, default=datetime.utcnow)

class Escalation(Base):
    __tablename__ = "escalations"
    escalation_id       = Column(String, primary_key=True, default=gen_uuid)
    repayment_id        = Column(String, ForeignKey("repayment_requests.repayment_id"), nullable=False)
    tenant_id           = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    assigned_to         = Column(String, nullable=True)
    escalation_reason   = Column(Text)
    agent_evidence      = Column(JSON, default=dict)
    employee_decision   = Column(String(20), default="pending")  # pending|approved|rejected
    employee_notes      = Column(Text, nullable=True)
    fraud_feedback_label= Column(Integer, nullable=True)
    created_at          = Column(DateTime, default=datetime.utcnow)
    resolved_at         = Column(DateTime, nullable=True)