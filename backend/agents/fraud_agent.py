"""
Agent 1 – Fraud Classifier
Pure Python + scikit-learn. No LLM needed — fast and reliable.
Uses trained RandomForest model if available, rule-based fallback if not.
"""
import os
import pickle
from datetime import datetime
from backend.api.schemas.agent_state import AgentState

MODEL_PATH = os.path.join(os.path.dirname(__file__), "../../ml/models/fraud_model.pkl")

def _load_model():
    path = os.path.abspath(MODEL_PATH)
    if os.path.exists(path):
        try:
            return pickle.load(open(path, "rb"))
        except Exception:
            return None
    return None

def _build_features(state: AgentState, meta: dict) -> list:
    now   = datetime.utcnow()
    avg   = float(meta.get("avg_repayment_30d", 500.0))
    ratio = round(state.repayment_amount / avg, 3) if avg > 0 else 1.0
    return [
        state.repayment_amount,
        avg,
        ratio,
        int(meta.get("attempts_last_1h", 1)),
        int(meta.get("attempts_last_24h", 1)),
        int(meta.get("days_since_last_repayment", 30)),
        int(bool(meta.get("is_new_device", False))),
        int(bool(meta.get("is_new_debit_account", False))),
        now.hour,
        int(now.weekday() >= 5),
        float(meta.get("card_utilisation_pct", 50.0)),
    ]

def _rule_based_score(state: AgentState, meta: dict) -> tuple:
    """Fallback scoring when model not trained yet."""
    score  = 0.10
    codes  = []
    avg    = float(meta.get("avg_repayment_30d", 500.0))
    ratio  = state.repayment_amount / avg if avg > 0 else 1.0

    if ratio > 5.0:
        score += 0.40; codes.append("amount_far_above_average")
    elif ratio > 3.0:
        score += 0.20; codes.append("amount_above_average")

    if int(meta.get("attempts_last_1h", 1)) > 2:
        score += 0.25; codes.append("high_velocity_attempts")

    if bool(meta.get("is_new_device", False)):
        score += 0.15; codes.append("new_device")

    if bool(meta.get("is_new_debit_account", False)):
        score += 0.15; codes.append("new_debit_account")

    now = datetime.utcnow()
    if now.hour < 5 or now.hour > 22:
        score += 0.10; codes.append("unusual_hour")

    if float(meta.get("card_utilisation_pct", 0)) >= 100:
        score += 0.10; codes.append("card_fully_utilised")

    return min(score, 0.99), codes


def run_fraud_agent(state: AgentState, meta: dict = None) -> AgentState:
    if meta is None:
        meta = {}

    model    = _load_model()
    features = _build_features(state, meta)

    if model:
        score        = float(model.predict_proba([features])[0][1])
        reason_codes = []
        # Still derive reason codes from rules for transparency
        _, reason_codes = _rule_based_score(state, meta)
    else:
        score, reason_codes = _rule_based_score(state, meta)

    state.fraud_score       = round(score, 3)
    state.fraud_risk_level  = (
        "low"    if score < 0.35 else
        "medium" if score < 0.70 else
        "high"
    )
    state.fraud_reason_codes = reason_codes

    state.audit_events.append({
        "event_type": "fraud_scored",
        "actor_id":   "fraud_agent_v1",
        "payload": {
            "score":        state.fraud_score,
            "risk":         state.fraud_risk_level,
            "reasons":      reason_codes,
            "model_used":   "random_forest" if model else "rule_based_fallback",
        }
    })
    return state