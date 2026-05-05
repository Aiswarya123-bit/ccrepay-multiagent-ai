"""
Monitoring & Debugging utilities for CC Repayment Multi-Agent System.
Provides: LangSmith tracing, structured logging, performance timing, alert thresholds.
"""
import os
import time
import logging
import functools
from datetime import datetime
from typing import Optional

# ── Structured Logger ────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("ccrepay")

# ── Thresholds ───────────────────────────────────────────────────────────────
FRAUD_HIGH_THRESHOLD   = float(os.getenv("FRAUD_HIGH_THRESHOLD",   "0.70"))
FRAUD_MEDIUM_THRESHOLD = float(os.getenv("FRAUD_MEDIUM_THRESHOLD", "0.35"))
SLOW_AGENT_SECONDS     = float(os.getenv("SLOW_AGENT_SECONDS",     "3.0"))


def log_agent_run(agent_name: str, inputs: dict, outputs: dict,
                  duration_ms: float, success: bool = True):
    """Structured log for every agent run — visible in Docker logs."""
    level = logging.INFO if success else logging.ERROR
    logger.log(level, f"AGENT_RUN | {agent_name} | "
                       f"duration={duration_ms:.0f}ms | "
                       f"success={success} | "
                       f"inputs={inputs} | outputs={outputs}")
    if duration_ms > SLOW_AGENT_SECONDS * 1000:
        logger.warning(f"SLOW_AGENT | {agent_name} took {duration_ms:.0f}ms "
                        f"(threshold: {SLOW_AGENT_SECONDS*1000:.0f}ms)")


def log_fraud_alert(customer_id: str, score: float,
                    risk: str, reasons: list, amount: float):
    """Logs high fraud scores as alerts."""
    if risk == "high":
        logger.warning(
            f"FRAUD_ALERT | customer={customer_id} | "
            f"score={score:.3f} | risk=HIGH | "
            f"amount=£{amount:.2f} | reasons={reasons}"
        )
    elif risk == "medium":
        logger.info(
            f"FRAUD_MEDIUM | customer={customer_id} | "
            f"score={score:.3f} | amount=£{amount:.2f}"
        )


def log_payment_result(customer_id: str, amount: float,
                       decision: str, receipt_id: Optional[str] = None,
                       reason: Optional[str] = None):
    """Logs final payment decision."""
    icons = {"approve": "✅", "reject": "❌", "escalate": "⏳"}
    icon  = icons.get(decision, "?")
    logger.info(
        f"PAYMENT | {icon} {decision.upper()} | "
        f"customer={customer_id} | amount=£{amount:.2f} | "
        f"receipt={receipt_id or 'N/A'} | reason={reason or ''}"
    )


def timer(agent_name: str):
    """Decorator that times agent execution and logs it."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result  = func(*args, **kwargs)
                elapsed = (time.time() - start) * 1000
                log_agent_run(agent_name, {}, {}, elapsed, success=True)
                return result
            except Exception as e:
                elapsed = (time.time() - start) * 1000
                log_agent_run(agent_name, {}, {"error": str(e)}, elapsed, success=False)
                raise
        return wrapper
    return decorator


def get_system_stats() -> dict:
    """Returns current system health stats for the debug endpoint."""
    from backend.db.database import engine
    from sqlalchemy import text

    stats = {
        "timestamp":        datetime.utcnow().isoformat(),
        "db_connected":     False,
        "chromadb_docs":    0,
        "groq_configured":  bool(os.getenv("GROQ_API_KEY", "")),
        "tracing_enabled":  os.getenv("LANGCHAIN_TRACING_V2", "false"),
    }

    # Check DB
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        stats["db_connected"] = True
    except Exception:
        pass

    # Check ChromaDB
    try:
        import chromadb
        chroma_path = os.getenv("CHROMA_PATH", "./data/embeddings")
        client = chromadb.PersistentClient(path=os.path.abspath(chroma_path))
        col = client.get_or_create_collection("policy_docs")
        stats["chromadb_docs"] = col.count()
    except Exception:
        pass

    return stats