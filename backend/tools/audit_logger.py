from backend.db.database import get_db_session
from backend.db.models import AuditEvent
from backend.api.schemas.agent_state import AgentState
from datetime import datetime

def log_events(state: AgentState):
    with get_db_session() as db:
        for ev in state.audit_events:
            db.add(AuditEvent(
                correlation_id = state.correlation_id,
                tenant_id      = state.tenant_id,
                repayment_id   = state.repayment_id or None,
                actor_type     = "agent",
                actor_id       = ev.get("actor_id", "system"),
                event_type     = ev.get("event_type", "unknown"),
                event_payload  = ev.get("payload", {}),
                created_at     = datetime.utcnow(),
            ))
    state.audit_events = []   # Clear after persisting
