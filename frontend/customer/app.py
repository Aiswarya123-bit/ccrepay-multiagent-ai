import streamlit as st
import requests
import os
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

st.set_page_config(page_title="MockBank | Customer Portal", page_icon="💳", layout="wide")

st.markdown("""
<style>
  #MainMenu, footer, header {visibility: hidden;}
  .block-container {padding: 0 2rem 2rem 2rem !important; max-width: 900px;}
  [data-testid="stSidebar"] {background: #0f1923 !important;}
  [data-testid="stSidebar"] * {color: #e8edf2 !important;}
  [data-testid="stSidebar"] .stButton > button {
    background: transparent !important; color: #e8edf2 !important;
    text-align: left !important; width: 100% !important;
    padding: 10px 14px !important; border-radius: 8px !important;
    border: 1px solid rgba(255,255,255,0.08) !important; margin-bottom: 4px !important;
  }
  [data-testid="stSidebar"] .stButton > button:hover {background: rgba(255,255,255,0.08) !important;}
  .stButton > button {border-radius: 8px !important; font-weight: 500 !important; border: none !important;}
  .card {background:#fff; border-radius:14px; padding:22px; box-shadow:0 2px 12px rgba(0,0,0,0.07); margin-bottom:14px; border:1px solid #f0f2f5;}
  .card-dark {background:linear-gradient(135deg,#1a3a5c,#2563a8); border-radius:14px; padding:22px; color:white; margin-bottom:14px;}
  .page-title {font-size:26px; font-weight:700; color:#0f2d4a; margin-bottom:4px;}
  .page-subtitle {font-size:14px; color:#7a8fa8; margin-bottom:20px;}
  .step-header {font-size:12px; font-weight:800; color:#1a56b0; text-transform:uppercase; letter-spacing:1px; margin:22px 0 8px 0; display:flex; align-items:center; gap:8px;}
  .step-num {background:#1a56b0; color:white; border-radius:50%; width:20px; height:20px; display:inline-flex; align-items:center; justify-content:center; font-size:11px; font-weight:800; flex-shrink:0;}
  .summary-box {background:#f0f7ff; border-radius:12px; border:1.5px solid #c2dcf7; padding:20px 24px; margin:16px 0; user-select:none; -webkit-user-select:none;}
  .summary-title {font-size:11px; font-weight:800; color:#1a3a5c; text-transform:uppercase; letter-spacing:0.8px; margin-bottom:14px;}
  .summary-row {display:flex; justify-content:space-between; padding:9px 0; border-bottom:1px solid #deeaf7; font-size:14px;}
  .summary-row:last-child {border-bottom:none;}
  .summary-label {color:#5a7a99;}
  .summary-value {color:#0f2d4a; font-weight:600;}
  .alert-success {background:#e6f9f0; border-left:4px solid #1a7a4a; border-radius:10px; padding:16px 20px; margin:12px 0; color:#0d4a2a;}
  .alert-error {background:#fdecea; border-left:4px solid #c0392b; border-radius:10px; padding:16px 20px; margin:12px 0; color:#7b1a13;}
  .alert-warning {background:#fef3e2; border-left:4px solid #e67e22; border-radius:10px; padding:16px 20px; margin:12px 0; color:#7b4a0a;}
  .badge {display:inline-block; padding:3px 12px; border-radius:20px; font-size:11px; font-weight:700;}
  .badge-green {background:#e6f9f0; color:#1a7a4a;}
  .badge-red {background:#fdecea; color:#c0392b;}
  .badge-orange {background:#fef3e2; color:#b7620a;}
  .badge-blue {background:#e8f0fe; color:#1a56b0;}
  .badge-gray {background:#f0f2f5; color:#5a6a7a;}
  .hist-card {background:#fff; border-radius:12px; padding:18px 20px; margin-bottom:10px; border:1px solid #eef0f3; box-shadow:0 1px 4px rgba(0,0,0,0.04);}
  .hist-amount {font-size:20px; font-weight:800; color:#0f2d4a;}
  .hist-meta {font-size:12px; color:#7a8fa8; margin-top:2px;}
  .hist-detail {font-size:13px; color:#5a6a7a; margin-top:8px; padding-top:8px; border-top:1px solid #f0f2f5;}
  div[data-testid="stRadio"] > label {font-size:14px !important; font-weight:700 !important; color:#0f2d4a !important; margin-bottom:8px !important;}
  div[data-testid="stRadio"] div[role="radiogroup"] {display:flex !important; flex-direction:row !important; gap:10px !important; flex-wrap:wrap !important;}
  div[data-testid="stRadio"] div[role="radiogroup"] label {
    background:#f4f6f9 !important; border:2px solid #e2e8f0 !important;
    border-radius:10px !important; padding:10px 20px !important;
    font-size:14px !important; font-weight:600 !important; color:#0f2d4a !important;
    cursor:pointer !important; min-width:130px !important; text-align:center !important;
  }
  div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
    background:#e8f0fe !important; border-color:#1a56b0 !important; color:#1a56b0 !important;
  }
  div[data-testid="stRadio"] div[role="radiogroup"] span {display:none !important;}
  div[data-testid="stRadio"] div[role="radiogroup"] p {margin:0 !important; font-size:14px !important; font-weight:600 !important;}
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
          <div style='font-size:22px;font-weight:800;color:#4FC3F7'>💳 MockBank</div>
          <div style='font-size:12px;color:#7a9ab8;margin-top:2px'>Customer Portal</div>
        </div>""", unsafe_allow_html=True)
        if st.session_state.user:
            st.markdown(f"""
            <div style='background:rgba(255,255,255,0.06);border-radius:10px;
                        padding:12px 16px;margin:0 8px 20px 8px'>
              <div style='font-size:13px;color:#7a9ab8'>Logged in as</div>
              <div style='font-size:15px;font-weight:700;color:#e8edf2;margin-top:2px'>
                {st.session_state.user['full_name']}</div>
            </div>""", unsafe_allow_html=True)
            for icon, label, key in [
                ("🏠","Dashboard","dashboard"),("💳","Make Repayment","repayment"),
                ("📋","History","history"),("❓","Policy Assistant","policy"),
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
          <div style='font-size:48px'>💳</div>
          <div style='font-size:28px;font-weight:800;color:#0f2d4a;margin-top:8px'>MockBank</div>
          <div style='font-size:15px;color:#7a8fa8;margin-top:4px'>Customer Repayment Portal</div>
        </div>""", unsafe_allow_html=True)
        email    = st.text_input("Email Address", placeholder="alice@example.com", key="login_email")
        password = st.text_input("Password", type="password", placeholder="••••••••", key="login_password")
        if st.button("Sign In →", use_container_width=True, type="primary", key="login_btn"):
            try:
                r = requests.post(f"{API}/auth/login", json={"email": email, "password": password})
                if r.status_code == 200:
                    data = r.json()
                    if data["role"] != "customer":
                        st.error("This portal is for customers only.")
                    else:
                        st.session_state.token = data["access_token"]
                        st.session_state.user  = data
                        st.session_state.page  = "dashboard"
                        st.rerun()
                else:
                    st.error(r.json().get("detail", "Invalid credentials"))
            except Exception as e:
                st.error(f"Cannot connect to server: {e}")
        st.markdown("""
        <div style='background:#f4f6f9;border-radius:10px;padding:14px 18px;
                    margin-top:16px;font-size:13px;color:#5a6a7a;text-align:center'>
          <b>Demo accounts</b> (password: <code>password123</code>)<br>
          alice@example.com · bob@example.com · carol@example.com
        </div>""", unsafe_allow_html=True)

def page_dashboard():
    st.markdown("<div class='page-title'>Dashboard</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='page-subtitle'>Welcome back, {st.session_state.user['full_name']}</div>", unsafe_allow_html=True)
    r = api("GET", "/repayments/my-cards")
    if r.status_code != 200: st.error("Could not load cards"); return
    cards = r.json()
    if not cards: st.info("No credit cards linked."); return
    total_balance = sum(float(c["current_balance"]) for c in cards)
    total_due     = sum(float(c["minimum_payment_due"]) for c in cards)
    active_cards  = len([c for c in cards if c["status"] == "active"])
    k1, k2, k3 = st.columns(3)
    for col, label, value, color in [
        (k1, "Total Balance", f"£{total_balance:,.2f}", "#1a56b0"),
        (k2, "Total Due",     f"£{total_due:,.2f}",    "#c0392b"),
        (k3, "Active Cards",  str(active_cards),        "#1a7a4a"),
    ]:
        col.markdown(f"""<div class='card' style='text-align:center;padding:20px'>
          <div style='font-size:12px;color:#7a8fa8;font-weight:700;text-transform:uppercase;letter-spacing:0.5px'>{label}</div>
          <div style='font-size:30px;font-weight:800;color:{color};margin-top:8px'>{value}</div>
        </div>""", unsafe_allow_html=True)
    st.markdown("**Your Cards**")
    for c in cards:
        balance = float(c["current_balance"]); limit = float(c["credit_limit"])
        util = (balance / limit * 100) if limit > 0 else 0
        due = float(c["minimum_payment_due"]); due_date = str(c["payment_due_date"])
        try: overdue = (datetime.today().date() - datetime.strptime(due_date, "%Y-%m-%d").date()).days
        except: overdue = 0
        bar_color = "#e74c3c" if util > 80 else "#f39c12" if util > 50 else "#4FC3F7"
        status_color = "#e74c3c" if c["status"] != "active" else "#1a7a4a"
        col1, col2 = st.columns([3, 2])
        with col1:
            st.markdown(f"""<div class='card-dark'>
              <div style='display:flex;justify-content:space-between'>
                <div><div style='font-size:11px;opacity:0.6;text-transform:uppercase;letter-spacing:1px'>Credit Card</div>
                <div style='font-size:20px;font-weight:800;margin-top:4px;letter-spacing:2px'>{c['card_pan_masked']}</div></div>
                <div style='font-size:13px;font-weight:700;opacity:0.9'>{c['card_type']}</div>
              </div>
              <div style='margin-top:20px'>
                <div style='font-size:12px;opacity:0.6'>Current Balance</div>
                <div style='font-size:24px;font-weight:800;margin-top:2px'>£{balance:,.2f}</div>
              </div>
              <div style='margin-top:12px'>
                <div style='display:flex;justify-content:space-between;font-size:11px;opacity:0.7;margin-bottom:4px'>
                  <span>Credit Used</span><span>{util:.1f}% of £{limit:,.0f}</span></div>
                <div style='background:rgba(255,255,255,0.2);border-radius:4px;height:5px'>
                  <div style='background:{bar_color};width:{min(util,100):.1f}%;height:5px;border-radius:4px'></div>
                </div>
              </div>
            </div>""", unsafe_allow_html=True)
        with col2:
            overdue_html = f"<div style='margin-top:10px;background:#fdecea;border-radius:8px;padding:8px 12px;font-size:12px;color:#c0392b;font-weight:600'>⚠ {overdue} days overdue</div>" if overdue > 0 else ""
            st.markdown(f"""<div class='card'>
              <div style='font-size:12px;color:#7a8fa8;font-weight:600;text-transform:uppercase;letter-spacing:0.5px'>Minimum Due</div>
              <div style='font-size:28px;font-weight:800;color:#0f2d4a;margin-top:6px'>£{due:,.2f}</div>
              <div style='font-size:13px;color:#7a8fa8;margin-top:4px'>Due: {due_date}</div>
              <div style='margin-top:12px'><span style='background:{status_color}1a;color:{status_color};padding:4px 12px;border-radius:20px;font-size:12px;font-weight:700'>{c["status"].upper()}</span></div>
              {overdue_html}
            </div>""", unsafe_allow_html=True)

def page_repayment():
    st.markdown("<div class='page-title'>Make a Repayment</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Securely pay your credit card balance</div>", unsafe_allow_html=True)

    rc = api("GET", "/repayments/my-cards")
    rd = api("GET", "/repayments/my-debit-accounts")
    if rc.status_code != 200 or rd.status_code != 200:
        st.error("Could not load account data. Please refresh."); return

    cards  = [c for c in rc.json() if c["status"] == "active"]
    debits = rd.json()
    if not cards:  st.warning("No active credit cards found."); return
    if not debits: st.warning("No saved debit accounts found."); return

    # ── Step 1: Card ──────────────────────────────────────────────────────
    st.markdown("<div class='step-header'><span class='step-num'>1</span> Select Credit Card</div>", unsafe_allow_html=True)
    card_labels   = [f"{c['card_type']}  {c['card_pan_masked']}  —  Balance £{float(c['current_balance']):,.2f}" for c in cards]
    card_idx      = st.selectbox("Credit Card", range(len(card_labels)), format_func=lambda i: card_labels[i], key="sel_card_idx", label_visibility="collapsed")
    selected_card = cards[card_idx]
    min_due = float(selected_card["minimum_payment_due"])
    balance = float(selected_card["current_balance"])

    # ── Step 2: Amount ────────────────────────────────────────────────────
    st.markdown("<div class='step-header'><span class='step-num'>2</span> Choose Repayment Amount</div>", unsafe_allow_html=True)
    amt_choice = st.radio(
        "Amount type",
        ["Minimum Payment", "Full Balance", "Custom Amount"],
        horizontal=True,
        key="amt_radio",
        label_visibility="collapsed"
    )
    if amt_choice == "Minimum Payment":
        amount = min_due
        st.markdown(f"<div style='background:#e6f9f0;border-radius:8px;padding:12px 16px;font-size:15px;color:#0d4a2a;font-weight:500;margin:8px 0'>✅ &nbsp; Minimum payment: <b>£{min_due:,.2f}</b></div>", unsafe_allow_html=True)
    elif amt_choice == "Full Balance":
        amount = balance
        st.markdown(f"<div style='background:#e6f9f0;border-radius:8px;padding:12px 16px;font-size:15px;color:#0d4a2a;font-weight:500;margin:8px 0'>✅ &nbsp; Full balance: <b>£{balance:,.2f}</b></div>", unsafe_allow_html=True)
    else:
        amount = st.number_input(
            "Enter custom amount (£)", min_value=1.0,
            max_value=float(balance) if balance > 0 else 999999.0,
            value=float(min_due) if min_due > 0 else 25.0,
            step=10.0, format="%.2f", key="custom_amount"
        )
        st.markdown(f"<div style='background:#e8f0fe;border-radius:8px;padding:10px 16px;font-size:13px;color:#1a3a7a;margin-top:4px'>Range: £1.00 – £{balance:,.2f}</div>", unsafe_allow_html=True)

    # ── Step 3: Debit account — NO columns, direct selectbox ─────────────
    st.markdown("<div class='step-header'><span class='step-num'>3</span> Select Debit Account</div>", unsafe_allow_html=True)
    debit_labels   = [f"{d['bank_name']}  |  {d['bank_ref']}  —  Available £{float(d['available_balance']):,.2f}" for d in debits]
    debit_idx      = st.selectbox("Debit Account", range(len(debit_labels)), format_func=lambda i: debit_labels[i], key="sel_debit_idx", label_visibility="collapsed")
    selected_debit = debits[debit_idx]
    avail          = float(selected_debit["available_balance"])

    # ── Payment Summary ───────────────────────────────────────────────────
    st.markdown(f"""
    <div class='summary-box'>
      <div class='summary-title'>Payment Summary</div>
      <div class='summary-row'>
        <span class='summary-label'>Credit Card</span>
        <span class='summary-value'>{selected_card['card_type']} {selected_card['card_pan_masked']}</span>
      </div>
      <div class='summary-row'>
        <span class='summary-label'>Payment Amount</span>
        <span class='summary-value' style='font-size:18px;color:#1a56b0'>£{amount:,.2f}</span>
      </div>
      <div class='summary-row'>
        <span class='summary-label'>From Bank</span>
        <span class='summary-value'>{selected_debit['bank_name']}</span>
      </div>
      <div class='summary-row'>
        <span class='summary-label'>Account Reference</span>
        <span class='summary-value'>{selected_debit['bank_ref']}</span>
      </div>
      <div class='summary-row'>
        <span class='summary-label'>Available Balance</span>
        <span class='summary-value' style='color:{"#1a7a4a" if avail >= amount else "#c0392b"}'>
          £{avail:,.2f} {"✓ Sufficient" if avail >= amount else "⚠ Insufficient"}
        </span>
      </div>
    </div>""", unsafe_allow_html=True)

    if st.button("🔐  Confirm & Process Payment", use_container_width=True, type="primary", key="pay_btn"):
        with st.spinner("Running AI agents — fraud check · verification · payment..."):
            r = api("POST", "/repayments/submit", json={
                "card_id":          selected_card["card_id"],
                "debit_account_id": selected_debit["account_id"],
                "amount":           amount,
            })
        if r.status_code == 200:
            res    = r.json()
            status = res.get("status", "")
            if status in ("approve", "approved"):
                st.markdown(f"""<div class='alert-success'>
                  ✅ <b>Payment Approved</b><br>
                  <span style='font-size:13px'>Receipt ID: <code>{res.get('receipt_id','')}</code></span>
                </div>""", unsafe_allow_html=True)
                st.balloons()
            elif status in ("reject", "rejected"):
                st.markdown(f"""<div class='alert-error'>
                  ❌ <b>Payment Declined</b><br>
                  <span style='font-size:13px'>{res.get('decision_reason','')}</span>
                </div>""", unsafe_allow_html=True)
            elif status in ("escalate", "escalated"):
                st.markdown(f"""<div class='alert-warning'>
                  ⏳ <b>Payment Under Review</b><br>
                  <span style='font-size:13px'>
                    Being reviewed by our team. Check History for updates.<br>
                    {res.get('decision_reason','')}
                  </span>
                </div>""", unsafe_allow_html=True)
            score = float(res.get("fraud_score") or 0)
            risk  = res.get("fraud_risk", "N/A")
            with st.expander("🔍 Agent Analysis"):
                r1, r2, r3 = st.columns(3)
                rcolor = {"low":"#1a7a4a","medium":"#b7620a","high":"#c0392b"}.get(risk,"#555")
                r1.markdown(f"""<div class='card' style='text-align:center;padding:16px'>
                  <div style='font-size:11px;color:#7a8fa8'>Fraud Score</div>
                  <div style='font-size:26px;font-weight:800;color:{rcolor}'>{score:.3f}</div>
                  <div style='background:{rcolor}1a;color:{rcolor};padding:3px 10px;border-radius:20px;font-size:11px;font-weight:700;display:inline-block;margin-top:4px'>{risk.upper()}</div>
                </div>""", unsafe_allow_html=True)
                r2.markdown(f"""<div class='card' style='text-align:center;padding:16px'>
                  <div style='font-size:11px;color:#7a8fa8'>Bank Verified</div>
                  <div style='font-size:15px;font-weight:700;color:#0f2d4a;margin-top:6px'>{res.get('bank_name','N/A')}</div>
                </div>""", unsafe_allow_html=True)
                r3.markdown(f"""<div class='card' style='text-align:center;padding:16px'>
                  <div style='font-size:11px;color:#7a8fa8'>Delinquency</div>
                  <div style='font-size:26px;font-weight:800;color:{"#c0392b" if (res.get("delinquency_days") or 0)>0 else "#0f2d4a"}'>{res.get('delinquency_days',0)}d</div>
                </div>""", unsafe_allow_html=True)
        else:
            st.error(f"Server error: {r.text}")

def page_history():
    st.markdown("<div class='page-title'>Repayment History</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Date-wise record of all your repayment transactions</div>", unsafe_allow_html=True)

    r = api("GET", "/repayments/history")
    if r.status_code != 200: st.error("Could not load history"); return
    rows = r.json()
    if not rows:
        st.info("No repayment history yet. Make your first repayment above."); return

    status_cfg = {
        "approved":  ("badge-green",  "✓ Approved",     "#1a7a4a"),
        "approve":   ("badge-green",  "✓ Approved",     "#1a7a4a"),
        "rejected":  ("badge-red",    "✗ Declined",     "#c0392b"),
        "reject":    ("badge-red",    "✗ Declined",     "#c0392b"),
        "escalated": ("badge-orange", "⏳ Under Review", "#e67e22"),
        "escalate":  ("badge-orange", "⏳ Under Review", "#e67e22"),
        "pending":   ("badge-blue",   "🔄 Processing",  "#1a56b0"),
    }
    risk_cfg = {
        "low":    ("badge-green",  "🟢 Low Risk"),
        "medium": ("badge-orange", "🟡 Medium Risk"),
        "high":   ("badge-red",    "🔴 High Risk"),
    }

    # Group by date
    from collections import defaultdict
    by_date = defaultdict(list)
    for row in rows:
        date_str = str(row.get("submitted_at", ""))[:10]
        by_date[date_str].append(row)

    for date_key in sorted(by_date.keys(), reverse=True):
        date_rows = by_date[date_key]
        try:
            display_date = datetime.strptime(date_key, "%Y-%m-%d").strftime("%A, %d %B %Y")
        except:
            display_date = date_key

        # Date header
        st.markdown(f"""
        <div style='display:flex;align-items:center;gap:12px;margin:20px 0 10px 0'>
          <div style='font-size:13px;font-weight:800;color:#1a56b0;text-transform:uppercase;letter-spacing:0.5px'>
            📅 {display_date}
          </div>
          <div style='flex:1;height:1px;background:#e2e8f0'></div>
          <div style='font-size:12px;color:#7a8fa8'>{len(date_rows)} transaction{"s" if len(date_rows)>1 else ""}</div>
        </div>""", unsafe_allow_html=True)

        for row in date_rows:
            status = row.get("status", "pending")
            sbadge, slabel, border_color = status_cfg.get(status, ("badge-gray", status.title(), "#d0d5dd"))
            risk = row.get("fraud_risk_level") or ""
            rbadge, rlabel = risk_cfg.get(risk, ("badge-gray", "N/A"))
            amount  = float(row.get("requested_amount", 0))
            time_str = str(row.get("submitted_at", ""))
            time_part = time_str[11:16] if len(time_str) > 10 else ""
            receipt = row.get("receipt_id") or "—"

            st.markdown(f"""
            <div class='hist-card' style='border-left:4px solid {border_color}'>
              <div style='display:flex;justify-content:space-between;align-items:flex-start'>
                <div>
                  <div class='hist-amount'>£{amount:,.2f}</div>
                  <div class='hist-meta'>🕐 {time_part} &nbsp;|&nbsp; {selected_card['card_type'] if 'selected_card' in dir() else ''}</div>
                </div>
                <div style='text-align:right'>
                  <span class='badge {sbadge}'>{slabel}</span><br>
                  <span class='badge {rbadge}' style='margin-top:6px;display:inline-block'>{rlabel}</span>
                </div>
              </div>
              <div class='hist-detail'>
                <div style='display:grid;grid-template-columns:1fr 1fr;gap:8px'>
                  <div><span style='color:#7a8fa8'>Receipt:</span> <code style='font-size:12px'>{receipt[:18]+"..." if len(receipt)>18 else receipt}</code></div>
                  <div><span style='color:#7a8fa8'>Fraud Score:</span> <b>{float(row.get("fraud_score") or 0):.3f}</b></div>
                </div>
              </div>
            </div>""", unsafe_allow_html=True)

def page_policy():
    st.markdown("<div class='page-title'>Policy Assistant</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Ask about fees, interest rates, bank holidays, repayment rules</div>", unsafe_allow_html=True)
    if "policy_chat" not in st.session_state: st.session_state.policy_chat = []
    quick = ["What is the late payment fee?","Interest rate on purchases?","UK bank holidays?","What if my payment fails?"]
    cols = st.columns(len(quick))
    for i, q in enumerate(quick):
        if cols[i].button(q, use_container_width=True, key=f"quick_{i}"):
            st.session_state.policy_chat.append({"role":"user","content":q})
            with st.spinner("Searching policy documents..."):
                r = api("POST", "/policy/ask", json={"question": q})
            if r.status_code == 200:
                res = r.json()
                st.session_state.policy_chat.append({"role":"assistant","content":res.get("answer",""),"sources":res.get("sources",[])})
            st.rerun()
    st.divider()
    for msg in st.session_state.policy_chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("sources"): st.caption(f"📄 {', '.join(msg['sources'])}")
    question = st.chat_input("Ask a policy question...", key="policy_input")
    if question:
        st.session_state.policy_chat.append({"role":"user","content":question})
        with st.spinner("Searching..."):
            r = api("POST", "/policy/ask", json={"question": question})
        if r.status_code == 200:
            res = r.json()
            st.session_state.policy_chat.append({"role":"assistant","content":res.get("answer",""),"sources":res.get("sources",[])})
        else:
            st.session_state.policy_chat.append({"role":"assistant","content":"Policy assistant unavailable."})
        st.rerun()

sidebar()
if not st.session_state.token:             page_login()
elif st.session_state.page == "dashboard": page_dashboard()
elif st.session_state.page == "repayment": page_repayment()
elif st.session_state.page == "history":   page_history()
elif st.session_state.page == "policy":    page_policy()
else:                                       page_dashboard()