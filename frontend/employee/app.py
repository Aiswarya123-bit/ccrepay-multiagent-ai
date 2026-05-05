import streamlit as st
import requests
import pandas as pd
from datetime import datetime

import os, socket
_url = os.getenv("API_URL", "")
if not _url:
    try:
        socket.getaddrinfo("ccrepay_backend", 8000)
        _url = "http://ccrepay_backend:8000"
    except Exception:
        _url = "http://localhost:8000"
API = _url

st.set_page_config(page_title="MockBank | Employee Portal", page_icon="🏦", layout="wide")

st.markdown("""
<style>
  #MainMenu, footer, header {visibility: hidden;}
  .block-container {padding: 0 2rem 2rem 2rem !important;}
  [data-testid="stSidebar"] {background: #0f1923 !important;}
  [data-testid="stSidebar"] * {color: #e8edf2 !important;}
  [data-testid="stSidebar"] .stButton > button {
    background: transparent !important; color: #e8edf2 !important;
    text-align: left !important; width: 100% !important;
    padding: 10px 14px !important; border-radius: 8px !important;
    border: 1px solid rgba(255,255,255,0.08) !important; margin-bottom: 4px !important;
  }
  [data-testid="stSidebar"] .stButton > button:hover { background: rgba(255,255,255,0.08) !important; }
  .stButton > button { border-radius: 8px !important; font-weight: 500 !important; border: none !important; }
  .card {
    background: #ffffff; border-radius: 14px; padding: 22px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.07); margin-bottom: 14px; border: 1px solid #f0f2f5;
  }
  .page-title  { font-size:26px; font-weight:700; color:#0f2d4a; margin-bottom:4px; }
  .page-subtitle { font-size:14px; color:#7a8fa8; margin-bottom:24px; }
  .section-title {
    font-size:13px; font-weight:700; color:#1a56b0;
    text-transform:uppercase; letter-spacing:0.8px; margin:20px 0 10px 0;
  }
  .badge { display:inline-block; padding:3px 12px; border-radius:20px; font-size:11px; font-weight:700; }
  .badge-green  { background:#e6f9f0; color:#1a7a4a; }
  .badge-red    { background:#fdecea; color:#c0392b; }
  .badge-orange { background:#fef3e2; color:#b7620a; }
  .badge-blue   { background:#e8f0fe; color:#1a56b0; }
  .badge-gray   { background:#f0f2f5; color:#5a6a7a; }
  .alert-success { background:#e6f9f0; border-left:4px solid #1a7a4a; border-radius:10px; padding:14px 18px; margin:10px 0; color:#0d4a2a; }
  .alert-error   { background:#fdecea; border-left:4px solid #c0392b; border-radius:10px; padding:14px 18px; margin:10px 0; color:#7b1a13; }
  div[data-testid="stForm"] { border: none !important; padding: 0 !important; }
</style>
""", unsafe_allow_html=True)

for k, v in {"token": None, "user": None, "page": "login"}.items():
    if k not in st.session_state:
        st.session_state[k] = v

def api(method, path, **kwargs):
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    return requests.request(method, f"{API}{path}", headers=headers, **kwargs)

def sidebar():
    with st.sidebar:
        st.markdown("""
        <div style='padding:24px 16px 16px 16px'>
          <div style='font-size:22px;font-weight:800;color:#f39c12'>🏦 MockBank</div>
          <div style='font-size:12px;color:#7a9ab8;margin-top:2px'>Employee Portal</div>
        </div>""", unsafe_allow_html=True)
        if st.session_state.user:
            role = st.session_state.user.get("role","employee")
            st.markdown(f"""
            <div style='background:rgba(255,255,255,0.06);border-radius:10px;
                        padding:12px 16px;margin:0 8px 20px 8px'>
              <div style='font-size:13px;color:#7a9ab8'>Signed in as</div>
              <div style='font-size:15px;font-weight:700;color:#e8edf2;margin-top:2px'>
                {st.session_state.user['full_name']}</div>
              <div style='font-size:11px;color:#f39c12;margin-top:4px;
                          text-transform:uppercase;font-weight:600'>{role}</div>
            </div>""", unsafe_allow_html=True)
            for icon, label, key in [
                ("📊","Dashboard","dashboard"),
                ("🚨","Escalation Queue","escalations"),
                ("🔍","Customer Lookup","nlp_query"),
                ("❓","Policy Assistant","policy"),
            ]:
                if st.button(f"{icon}  {label}", key=f"nav_{key}", use_container_width=True):
                    st.session_state.page = key; st.rerun()
            st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
            if st.button("🚪  Logout", use_container_width=True):
                for k in ["token","user"]: st.session_state[k] = None
                st.session_state.page = "login"; st.rerun()

def page_login():
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("<div style='height:60px'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='text-align:center;margin-bottom:32px'>
          <div style='font-size:48px'>🏦</div>
          <div style='font-size:28px;font-weight:800;color:#0f2d4a;margin-top:8px'>MockBank</div>
          <div style='font-size:15px;color:#7a8fa8;margin-top:4px'>Employee & Fraud Analyst Portal</div>
        </div>""", unsafe_allow_html=True)
        email    = st.text_input("Employee Email", placeholder="emp.sarah@mockbank.com", key="emp_login_email")
        password = st.text_input("Password", type="password", placeholder="••••••••", key="emp_login_password")
        if st.button("Sign In →", use_container_width=True, type="primary"):
            try:
                r = requests.post(f"{API}/auth/login", json={"email": email, "password": password})
                if r.status_code == 200:
                    data = r.json()
                    if data["role"] == "customer":
                        st.error("Customers please use the Customer Portal.")
                    else:
                        st.session_state.token = data["access_token"]
                        st.session_state.user  = data
                        st.session_state.page  = "dashboard"
                        st.rerun()
                else:
                    st.error(r.json().get("detail","Invalid credentials"))
            except Exception as e:
                st.error(f"Cannot connect: {e}")
        st.markdown("""
        <div style='background:#f4f6f9;border-radius:10px;padding:14px 18px;
                    margin-top:16px;font-size:13px;color:#5a6a7a;text-align:center'>
          <b>Demo</b>: emp.sarah@mockbank.com · emp.james@mockbank.com<br>
          Password: <code>password123</code>
        </div>""", unsafe_allow_html=True)

def page_dashboard():
    st.markdown("<div class='page-title'>Operations Dashboard</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Real-time repayment monitoring</div>", unsafe_allow_html=True)
    rq = api("GET", "/employee/queue")
    re = api("GET", "/employee/escalations")
    queue = rq.json() if rq.status_code == 200 else []
    escs  = re.json() if re.status_code == 200 else []
    total     = len(queue)
    approved  = len([q for q in queue if q.get("status") in ("approved","approve")])
    escalated = len(escs)
    high_risk = len([q for q in queue if q.get("fraud_risk_level") == "high"])
    k1,k2,k3,k4 = st.columns(4)
    for col, label, value, color, icon in [
        (k1,"Total Requests",total,"#1a56b0","📥"),
        (k2,"Approved",approved,"#1a7a4a","✅"),
        (k3,"Pending Review",escalated,"#b7620a","⏳"),
        (k4,"High Risk",high_risk,"#c0392b","🔴"),
    ]:
        col.markdown(f"""
        <div class='card' style='text-align:center;padding:20px'>
          <div style='font-size:22px'>{icon}</div>
          <div style='font-size:28px;font-weight:800;color:{color};margin:6px 0'>{value}</div>
          <div style='font-size:12px;color:#7a8fa8;font-weight:600;
                      text-transform:uppercase;letter-spacing:0.5px'>{label}</div>
        </div>""", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Date-wise Repayment Requests</div>", unsafe_allow_html=True)
    if not queue:
        st.info("No repayment requests yet."); return
    rows = []
    for q in queue:
        submitted = str(q.get("submitted_at",""))[:16].replace("T"," ")
        score     = float(q.get("fraud_score") or 0)
        risk      = (q.get("fraud_risk_level","") or "").upper()
        status    = (q.get("status","") or "").upper()
        rows.append({
            "Date & Time": submitted,
            "Customer":    q.get("full_name",""),
            "Card":        q.get("card_pan_masked",""),
            "Bank":        q.get("bank_name",""),
            "Amount (£)":  float(q.get("requested_amount",0)),
            "Fraud Score": score,
            "Risk":        risk,
            "Status":      status,
        })
    df = pd.DataFrame(rows)
    def style_risk(val):
        return {"HIGH":"color:#c0392b;font-weight:700;background:#fdecea",
                "MEDIUM":"color:#b7620a;font-weight:700;background:#fef3e2",
                "LOW":"color:#1a7a4a;font-weight:700;background:#e6f9f0"}.get(val,"")
    def style_status(val):
        return {"APPROVED":"color:#1a7a4a;font-weight:700","APPROVE":"color:#1a7a4a;font-weight:700",
                "REJECTED":"color:#c0392b;font-weight:700","REJECT":"color:#c0392b;font-weight:700",
                "ESCALATED":"color:#b7620a;font-weight:700","ESCALATE":"color:#b7620a;font-weight:700",
                "PENDING":"color:#1a56b0;font-weight:700"}.get(val,"")
    def style_score(val):
        if val >= 0.7: return "color:#c0392b;font-weight:700"
        elif val >= 0.35: return "color:#b7620a;font-weight:700"
        return "color:#1a7a4a;font-weight:700"
    styled = (df.style
              .applymap(style_risk, subset=["Risk"])
              .applymap(style_status, subset=["Status"])
              .applymap(style_score, subset=["Fraud Score"])
              .format({"Fraud Score": "{:.3f}", "Amount (£)": "£{:,.2f}"}))
    st.dataframe(styled, use_container_width=True, height=420)

def page_escalations():
    st.markdown("<div class='page-title'>Escalation Review Queue</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>High-risk payments awaiting your approval.</div>", unsafe_allow_html=True)
    r = api("GET", "/employee/escalations")
    if r.status_code != 200:
        st.error("Could not load escalations"); return
    escs = r.json()
    if not escs:
        st.markdown("""
        <div style='background:#e6f9f0;border-radius:12px;padding:24px;text-align:center;color:#0d4a2a'>
          <div style='font-size:32px'>✅</div>
          <div style='font-size:18px;font-weight:700;margin-top:8px'>Queue is clear</div>
          <div style='font-size:14px;margin-top:4px;opacity:0.8'>No pending escalations</div>
        </div>""", unsafe_allow_html=True)
        return
    for esc in escs:
        ev    = esc.get("agent_evidence", {})
        rep   = esc.get("repayment", {})
        risk  = rep.get("fraud_risk","")
        score = float(ev.get("fraud_score") or 0)
        rcolor = {"high":"#c0392b","medium":"#b7620a","low":"#1a7a4a"}.get(risk,"#555")
        submitted = str(rep.get("submitted_at",""))[:16].replace("T"," ")
        with st.expander(
            f"{'🔴' if risk=='high' else '🟠'}  £{rep.get('amount',0):,.2f}  —  Score: {score:.3f}  —  {submitted}",
            expanded=True
        ):
            c1,c2,c3,c4 = st.columns(4)
            c1.markdown(f"""
            <div class='card' style='text-align:center;padding:16px'>
              <div style='font-size:11px;color:#7a8fa8'>Fraud Score</div>
              <div style='font-size:28px;font-weight:800;color:{rcolor}'>{score:.3f}</div>
              <div style='background:{rcolor}1a;color:{rcolor};padding:3px 12px;border-radius:20px;
                          font-size:11px;font-weight:700;display:inline-block;margin-top:4px'>{risk.upper()}</div>
            </div>""", unsafe_allow_html=True)
            c2.markdown(f"""
            <div class='card' style='text-align:center;padding:16px'>
              <div style='font-size:11px;color:#7a8fa8'>Amount</div>
              <div style='font-size:24px;font-weight:800;color:#0f2d4a'>£{rep.get('amount',0):,.2f}</div>
              <div style='font-size:12px;color:#7a8fa8;margin-top:4px'>{submitted}</div>
            </div>""", unsafe_allow_html=True)
            c3.markdown(f"""
            <div class='card' style='text-align:center;padding:16px'>
              <div style='font-size:11px;color:#7a8fa8'>Bank</div>
              <div style='font-size:16px;font-weight:700;color:#0f2d4a;margin-top:6px'>{ev.get('bank_name','N/A')}</div>
              <div style='font-size:12px;color:#7a8fa8;margin-top:4px'>Debit Account</div>
            </div>""", unsafe_allow_html=True)
            c4.markdown(f"""
            <div class='card' style='text-align:center;padding:16px'>
              <div style='font-size:11px;color:#7a8fa8'>Delinquency</div>
              <div style='font-size:28px;font-weight:800;
                          color:{"#c0392b" if (ev.get("delinquency_days") or 0)>0 else "#1a7a4a"}'>
                {ev.get('delinquency_days',0)}d</div>
              <div style='font-size:12px;color:#7a8fa8;margin-top:4px'>Days Overdue</div>
            </div>""", unsafe_allow_html=True)
            reasons = ev.get("fraud_reasons",[])
            if reasons:
                st.markdown("<div class='section-title'>Fraud Signals</div>", unsafe_allow_html=True)
                rcols = st.columns(len(reasons))
                for i, code in enumerate(reasons):
                    rcols[i].markdown(f"""
                    <div style='background:#fdecea;border-radius:8px;padding:10px 14px;
                                text-align:center;font-size:12px;font-weight:600;color:#c0392b'>
                      ⚠ {code.replace("_"," ").title()}</div>""", unsafe_allow_html=True)
            st.markdown("<div class='section-title'>Escalation Reason</div>", unsafe_allow_html=True)
            st.markdown(f"""
            <div style='background:#fef3e2;border-radius:8px;padding:14px 18px;
                        font-size:14px;color:#7b4a0a;border-left:4px solid #e67e22'>
              {esc.get('escalation_reason','')}</div>""", unsafe_allow_html=True)
            st.markdown("<div class='section-title'>Your Decision</div>", unsafe_allow_html=True)
            notes = st.text_area("Notes (required)", key=f"notes_{esc['escalation_id']}",
                                 placeholder="e.g. Verified by phone. Transaction confirmed legitimate.", height=80)
            b1, b2, _ = st.columns([1,1,2])
            with b1:
                if st.button("✅  Approve", key=f"approve_{esc['escalation_id']}", type="primary", use_container_width=True):
                    if not notes.strip():
                        st.error("Add a note first.")
                    else:
                        r2 = api("POST", f"/employee/escalations/{esc['escalation_id']}/decide",
                                 json={"decision":"approved","notes":notes,"fraud_label":0})
                        if r2.status_code == 200:
                            st.markdown(f"<div class='alert-success'>✅ Approved. Receipt: <code>{r2.json().get('receipt_id','')}</code></div>", unsafe_allow_html=True)
                            st.rerun()
                        else: st.error(f"Failed: {r2.text}")
            with b2:
                if st.button("❌  Reject", key=f"reject_{esc['escalation_id']}", use_container_width=True):
                    if not notes.strip():
                        st.error("Add a note first.")
                    else:
                        r2 = api("POST", f"/employee/escalations/{esc['escalation_id']}/decide",
                                 json={"decision":"rejected","notes":notes,"fraud_label":1})
                        if r2.status_code == 200:
                            st.markdown("<div class='alert-error'>❌ Payment rejected.</div>", unsafe_allow_html=True)
                            st.rerun()
                        else: st.error(f"Failed: {r2.text}")

def page_nlp_query():
    st.markdown("<div class='page-title'>Customer Lookup</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Ask in plain English — AI converts to a safe database query</div>", unsafe_allow_html=True)
    col1, col2 = st.columns([3,1])
    with col1:
        question = st.text_input("Your question", placeholder="e.g. How many days overdue is this customer?")
    with col2:
        customer_id = st.text_input("Customer ID", placeholder="u-cust-0001")
    examples = ["How many days overdue?","Which debit bank?","Show repayment history","List debit accounts"]
    ecols = st.columns(len(examples))
    for i, ex in enumerate(examples):
        if ecols[i].button(ex, use_container_width=True): question = ex
    if st.button("🔍  Run Query", type="primary"):
        if not question: st.warning("Enter a question first."); return
        with st.spinner("AI translating question to database query..."):
            r = api("POST", "/employee/nlp-query", json={"question": question, "customer_id": customer_id or None})
        if r.status_code == 200:
            res = r.json()
            if res.get("error"):
                st.error(f"❌ {res['error']}")
            else:
                st.markdown(f"""
                <div style='background:#e8f0fe;border-radius:8px;padding:12px 16px;
                            font-size:13px;color:#1a3a7a;margin-bottom:12px'>
                  🤖 Template: <code>{res.get('template','N/A')}</code> — {res.get('explanation','')}
                </div>""", unsafe_allow_html=True)
                rows = res.get("rows",[])
                if rows: st.dataframe(pd.DataFrame(rows), use_container_width=True)
                else: st.info("No data returned.")
        else: st.error(f"Query failed: {r.text}")

def page_policy():
    st.markdown("<div class='page-title'>Policy Assistant</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Ask about fees, interest rates, bank rules, holidays</div>", unsafe_allow_html=True)
    quick = ["What is the late payment fee?","Cash advance interest rate?","UK bank holidays?","After 2 failed payments?"]
    cols = st.columns(len(quick))
    for i, q in enumerate(quick):
        if cols[i].button(q, use_container_width=True):
            if "emp_chat" not in st.session_state: st.session_state.emp_chat = []
            st.session_state.emp_chat.append({"role":"user","content":q})
            with st.spinner("Searching..."):
                r = api("POST", "/policy/ask", json={"question": q})
            if r.status_code == 200:
                res = r.json()
                st.session_state.emp_chat.append({"role":"assistant","content":res.get("answer",""),"sources":res.get("sources",[])})
            st.rerun()
    st.divider()
    if "emp_chat" not in st.session_state: st.session_state.emp_chat = []
    for msg in st.session_state.emp_chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("sources"): st.caption(f"📄 {', '.join(msg['sources'])}")
    question = st.chat_input("Ask a policy question...")
    if question:
        st.session_state.emp_chat.append({"role":"user","content":question})
        with st.spinner("Searching policy documents..."):
            r = api("POST", "/policy/ask", json={"question": question})
        if r.status_code == 200:
            res = r.json()
            st.session_state.emp_chat.append({"role":"assistant","content":res.get("answer",""),"sources":res.get("sources",[])})
        else:
            st.session_state.emp_chat.append({"role":"assistant","content":"Policy assistant unavailable."})
        st.rerun()

sidebar()
if not st.session_state.token:               page_login()
elif st.session_state.page == "dashboard":   page_dashboard()
elif st.session_state.page == "escalations": page_escalations()
elif st.session_state.page == "nlp_query":   page_nlp_query()
elif st.session_state.page == "policy":      page_policy()
else:                                         page_dashboard()