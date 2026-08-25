import streamlit as st
import pandas as pd
import json
import os
from payback_engine import PayBackAgent, OrderState

st.set_page_config(page_title="PayBack — AI Revenue Recovery", page_icon="💳", layout="wide")

st.title("💳 PayBack — Bounded AI Revenue Recovery Agent")
st.caption("Razorpay AI Buildathon · Track 03 (AI Revenue Recovery) · Ground-Truth Evaluator")

if not os.path.exists("dataset_100.json"):
    st.error("⚠️ dataset_100.json not found. Run python generate_dataset.py first.")
    st.stop()

with open("dataset_100.json", "r", encoding="utf-8") as f:
    dataset = json.load(f)

st.sidebar.header("⚙️ Policy Controls")
conf_threshold = st.sidebar.slider("Confidence Gate Threshold", 0.50, 0.99, 0.85, 0.01)

agent = PayBackAgent(confidence_threshold=conf_threshold)
for ev in dataset:
    agent.process_webhook_event(ev)

total_events = len(dataset)
total_at_risk = sum(d["amount"] for d in dataset)
total_recovered = sum(d["amount"] for d in dataset if d["order_id"] in agent.recovered_orders)
rec_rate = (len(agent.recovered_orders) / total_events) * 100 if total_events else 0
money_rec_rate = (total_recovered / total_at_risk) * 100 if total_at_risk else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Revenue at Risk", f"₹{total_at_risk:,.2f}")
c2.metric("Total Recovered (GMV)", f"₹{total_recovered:,.2f}", f"{money_rec_rate:.1f}%")
c3.metric("Recovery Rate", f"{rec_rate:.1f}%", f"{len(agent.recovered_orders)}/{total_events} Orders")
c4.metric("Exceptions / Escalations", len(agent.exception_queue), "Safety Gated")

st.divider()

t1, t2, t3 = st.tabs(["📊 Audit Trail", "🚨 Merchant Review Queue (Exceptions)", "🎬 Live Event Inspector"])

with t1:
    audit_df = pd.DataFrame([a.model_dump() for a in agent.audit_log])
    if not audit_df.empty:
        st.dataframe(audit_df[["timestamp", "order_id", "failure_code", "diagnosis_path", "confidence", "selected_strategy", "current_state", "recovered", "amount"]], use_container_width=True)
    else:
        st.info("No audit logs available.")

with t2:
    exc_df = pd.DataFrame([e.model_dump() for e in agent.exception_queue])
    if not exc_df.empty:
        st.dataframe(exc_df, use_container_width=True)
    else:
        st.success("No exceptions logged.")

with t3:
    order_ids = [d["order_id"] for d in dataset]
    pick = st.selectbox("Inspect Order Event:", order_ids)
    raw_ev = next(d for d in dataset if d["order_id"] == pick)
    logs = [a.model_dump() for a in agent.audit_log if a.order_id == pick]
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Inbound Webhook Payload**")
        st.json(raw_ev)
    with col_b:
        st.markdown("**Audit Record & State Transition**")
        st.json(logs if logs else {"status": "Blocked at Idempotency or Policy Gate"})
