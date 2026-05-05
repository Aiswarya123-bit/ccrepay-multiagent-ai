"""
NLP-to-SQL Agent — Employee Tool
Converts plain English question → safe pre-approved SQL template name + params.
The LLM never writes raw SQL. Only picks from the allowlist.
"""
import os
import json

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL    = os.getenv("LLM_MODEL", "llama3-8b-8192")

TEMPLATE_REGISTRY = {
    "get_delinquency_info":        "Overdue / delinquency days for a customer's credit cards",
    "get_debit_account":           "Verify which bank a specific debit account belongs to",
    "get_customer_debit_accounts": "List all debit bank accounts for a customer",
    "get_customer_cards":          "List all credit cards for a customer",
    "get_repayment_history":       "Last 10 repayment attempts for a customer",
    "get_pending_repayments":      "All pending or escalated repayments across the tenant",
    "get_customer_card":           "Details of one specific credit card for a customer",
}

SYSTEM_PROMPT = """You are a banking data assistant. Map the employee's question to the correct pre-approved query template.

Available templates:
{templates}

Required parameters:
- get_delinquency_info:        customer_id, tenant_id
- get_debit_account:           account_id, customer_id, tenant_id
- get_customer_debit_accounts: customer_id, tenant_id
- get_customer_cards:          customer_id, tenant_id
- get_repayment_history:       customer_id, tenant_id
- get_pending_repayments:      tenant_id
- get_customer_card:           customer_id, card_id, tenant_id

Rules:
1. Respond ONLY with valid JSON — no markdown, no explanation outside JSON.
2. Never write raw SQL.
3. If no template fits, set "template" to null.

Required JSON format:
{{"template": "<name_or_null>", "params": {{"key": "value"}}, "explanation": "one sentence"}}
""".format(templates=json.dumps(TEMPLATE_REGISTRY, indent=2))


def _call_groq(question: str, context: dict) -> dict:
    if not GROQ_API_KEY or GROQ_API_KEY.startswith("gsk_your"):
        return {"error": "GROQ_API_KEY not configured in .env", "rows": []}

    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        msg    = f"Employee question: {question}\nContext available: {json.dumps(context)}"

        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": msg},
            ],
            temperature=0.0,
            max_tokens=300,
        )
        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if model wraps in ```json
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        return json.loads(raw)

    except json.JSONDecodeError:
        return {"error": "LLM returned invalid JSON. Try rephrasing your question.", "rows": []}
    except Exception as e:
        return {"error": f"Groq API error: {str(e)}", "rows": []}


def run_nlp_sql_agent(question: str, context: dict) -> dict:
    """
    context = {customer_id, card_id, account_id, tenant_id}
    Returns  {template, params, explanation, rows, error}
    """
    from backend.tools.sql_tools import safe_query

    parsed = _call_groq(question, context)

    if "error" in parsed and "rows" in parsed:
        return parsed  # propagate Groq error

    template    = parsed.get("template")
    params      = parsed.get("params", {})
    explanation = parsed.get("explanation", "")

    if not template:
        return {
            "template":    None,
            "explanation": explanation or "No matching query for this question.",
            "rows":        []
        }

    # Inject any missing context params automatically
    for key in ["customer_id", "tenant_id", "card_id", "account_id"]:
        if key in context and context[key] and key not in params:
            params[key] = context[key]

    try:
        rows = safe_query(template, params)
        return {
            "template":    template,
            "params":      params,
            "explanation": explanation,
            "rows":        rows
        }
    except ValueError as e:
        return {"error": f"Safety check blocked: {str(e)}", "template": template, "rows": []}
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "template": template, "rows": []}