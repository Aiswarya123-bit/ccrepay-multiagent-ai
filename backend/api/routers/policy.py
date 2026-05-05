from fastapi import APIRouter, Depends
from backend.utils.auth import get_current_user
from backend.agents.rag_agent import run_rag_agent
from backend.api.schemas.agent_state import PolicyQuestion

router = APIRouter()

@router.post("/ask")
def ask_policy(body: PolicyQuestion, user=Depends(get_current_user)):
    result = run_rag_agent(body.question, user_role=user.role)
    return result
