"""
Multi-Agent Orchestrator with LangSmith tracing.
Each agent is wrapped with @traceable so every run appears in LangSmith dashboard.
"""
import os
from backend.api.schemas.agent_state import AgentState
from backend.agents.fraud_agent import run_fraud_agent
from backend.agents.verification_agent import run_verification_agent
from backend.agents.payment_agent import run_payment_agent

# LangSmith tracing — only active if LANGCHAIN_TRACING_V2=true
TRACING_ENABLED = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"

def _get_tracer():
    if TRACING_ENABLED:
        try:
            from langsmith import traceable
            return traceable
        except ImportError:
            pass
    # No-op decorator when tracing disabled
    def noop(func=None, **kwargs):
        if func: return func
        def wrapper(f): return f
        return wrapper
    return noop

traceable = _get_tracer()

@traceable(name="Agent 1: Fraud Classifier", run_type="chain")
def _traced_fraud(state: AgentState, meta: dict) -> AgentState:
    return run_fraud_agent(state, meta)

@traceable(name="Agent 2: Verification", run_type="chain")
def _traced_verify(state: AgentState) -> AgentState:
    return run_verification_agent(state)

@traceable(name="Agent 3: Payment Decision", run_type="chain")
def _traced_payment(state: AgentState, employee_approved: bool) -> AgentState:
    return run_payment_agent(state, employee_approved=employee_approved)

@traceable(name="Repayment Workflow", run_type="chain",
           metadata={"project": "ccrepay-multiagent", "version": "1.0"})
def run_workflow(
    state: AgentState,
    meta: dict = None,
    employee_approved: bool = False
) -> AgentState:
    if meta is None:
        meta = {}

    print(f"[Orchestrator] START — customer={state.customer_id} amount=£{state.repayment_amount}")

    # Agent 1: Fraud
    state = _traced_fraud(state, meta)
    print(f"[Agent 1 Fraud] score={state.fraud_score} risk={state.fraud_risk_level}")

    if state.fraud_risk_level == "high":
        state.decision = "escalate"
        state.decision_reason = (
            f"High fraud risk ({state.fraud_score:.3f}). "
            f"Signals: {', '.join(state.fraud_reason_codes) if state.fraud_reason_codes else 'unusual pattern'}."
        )
        print(f"[Orchestrator] ROUTE → ESCALATE")
        _persist_audit(state)
        return state

    # Agent 2: Verification
    state = _traced_verify(state)
    print(f"[Agent 2 Verify] status={state.verification_status} balance=£{state.available_balance}")

    if state.decision == "reject":
        print(f"[Orchestrator] ROUTE → REJECT")
        _persist_audit(state)
        return state

    if state.fraud_risk_level == "medium" and not employee_approved:
        state.decision = "escalate"
        state.decision_reason = f"Medium fraud risk ({state.fraud_score:.3f}). Awaiting employee review."
        print(f"[Orchestrator] ROUTE → ESCALATE (medium)")
        _persist_audit(state)
        return state

    # Agent 3: Payment
    state = _traced_payment(state, employee_approved)
    print(f"[Agent 3 Payment] decision={state.decision} receipt={state.receipt_id}")

    _persist_audit(state)
    print(f"[Orchestrator] DONE — decision={state.decision}")
    return state


@traceable(name="Agent 4: Policy RAG", run_type="retriever")
def run_rag_workflow(question: str, user_role: str = "customer") -> dict:
    from backend.agents.rag_agent import run_rag_agent
    return run_rag_agent(question, user_role)


@traceable(name="NLP SQL Agent", run_type="chain")
def run_nlp_sql_workflow(question: str, context: dict) -> dict:
    from backend.agents.nlp_sql_agent import run_nlp_sql_agent
    return run_nlp_sql_agent(question, context)


def _persist_audit(state: AgentState):
    try:
        from backend.tools.audit_logger import log_events
        log_events(state)
    except Exception as e:
        print(f"[Orchestrator] Audit log warning: {e}")