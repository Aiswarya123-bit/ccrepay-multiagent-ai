"""
Agent 4 – Policy RAG Agent
ChromaDB 0.5.x + Groq API (llama-3.3-70b-versatile)
"""
import os
import chromadb

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL    = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
CHROMA_PATH  = os.getenv("CHROMA_PATH", "./data/embeddings")

SYSTEM_PROMPT = """You are a helpful banking policy assistant for MockBank credit card repayment system.
Answer ONLY using the policy context provided below.
If the answer is not in the context, say: "I cannot confirm this from our policy documents. Please contact customer support."
Always mention which policy document your answer comes from.
Be concise, clear and friendly. Format currency as GBP (£).
"""

def _get_collection():
    try:
        client = chromadb.PersistentClient(path=os.path.abspath(CHROMA_PATH))
        return client.get_or_create_collection("policy_docs")
    except Exception as e:
        raise RuntimeError(f"ChromaDB error: {e}")

def _call_groq(context: str, question: str) -> str:
    if not GROQ_API_KEY or GROQ_API_KEY.startswith("gsk_your"):
        return "⚠️ Groq API key not configured. Add GROQ_API_KEY to your .env file."
    try:
        from groq import Groq
        client   = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": f"Policy Context:\n{context}\n\nQuestion: {question}"}
            ],
            temperature=0.1,
            max_tokens=600,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"⚠️ AI assistant temporarily unavailable: {str(e)}"

def run_rag_agent(question: str, user_role: str = "customer") -> dict:
    try:
        collection = _get_collection()
        count = collection.count()

        if count == 0:
            return {
                "answer": "📄 Policy documents not loaded yet. Please run: python infra/scripts/ingest_policies.py",
                "sources": [],
                "confidence": 0.0
            }

        results = collection.query(query_texts=[question], n_results=min(3, count))
        docs    = results.get("documents", [[]])[0]
        metas   = results.get("metadatas", [[]])[0]
        sources = [m.get("source", "policy").replace(".md","") for m in metas]

        if not docs:
            return {"answer": "No relevant policy found. Please contact customer support.", "sources": [], "confidence": 0.0}

        context = "\n\n---\n\n".join([f"[From: {sources[i]}]\n{docs[i]}" for i in range(len(docs))])
        answer  = _call_groq(context, question)

        return {
            "answer":     answer,
            "sources":    list(dict.fromkeys(sources)),
            "confidence": 0.88
        }

    except Exception as e:
        return {"answer": f"Policy assistant error: {str(e)}", "sources": [], "confidence": 0.0}