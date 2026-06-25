"""
DB-Genie: Healthcare Insurance NLP Analytics
Streamlit chat-style interface powered by LangGraph + Databricks Genie.
"""

import sys
import os
import json

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import plotly.io as pio

from config.settings import APP_TITLE
from graph.pipeline import run_question

# ─── Page Config ───
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🧞",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Session State Init ───
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = ""


# ─── Sidebar ───
with st.sidebar:
    st.title("🧞 DB-Genie")
    st.caption("NLP Analytics for Healthcare Insurance")
    st.divider()

    st.subheader("Sample Questions")
    sample_questions = [
        "What is the claim denial rate by reason?",
        "Show monthly claims trend for the last 2 years",
        "What are the top 10 drugs by plan spend?",
        "What is the prior auth approval rate by service type?",
        "Which providers have the highest claim volume?",
        "What is the risk score distribution by plan?",
        "Show grievance trends by priority level",
        "What is the premium collection rate by plan?",
        "Compare generic vs brand drug utilization",
        "What are the top 5 most expensive diagnoses?",
    ]
    for q in sample_questions:
        if st.button(q, key=f"sample_{hash(q)}", use_container_width=True):
            st.session_state.pending_question = q

    st.divider()

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_id = ""
        st.rerun()

    st.divider()
    st.subheader("Connection Status")
    host = os.getenv("DATABRICKS_HOST", "Not configured")
    space = os.getenv("GENIE_SPACE_ID", "Not configured")
    st.text(f"Host: {host[:40]}...")
    st.text(f"Genie Space: {space[:20]}...")


# ─── Main Chat Area ───
st.title(APP_TITLE)

# Display message history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        # Render stored chart if present
        if msg.get("chart_json"):
            try:
                fig = pio.from_json(msg["chart_json"])
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                pass

        # Show SQL in expander if present
        if msg.get("sql"):
            with st.expander("📝 Generated SQL"):
                st.code(msg["sql"], language="sql")

        # Show metadata if present
        if msg.get("metadata"):
            with st.expander("ℹ️ Details"):
                st.json(msg["metadata"])


def process_question(question: str):
    """Run question through pipeline and display results."""
    # Add user message
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # Process with pipeline
    with st.chat_message("assistant"):
        with st.spinner("🧞 Analyzing your question... (may take up to a few minutes if the warehouse is starting)"):
            result = run_question(
                question=question,
                conversation_id=st.session_state.conversation_id,
            )

        # Update conversation ID for follow-ups
        if result.get("conversation_id"):
            st.session_state.conversation_id = result["conversation_id"]

        # Build response
        response_parts = []
        msg_data = {"role": "assistant", "content": ""}

        # Narrative summary
        narrative = result.get("narrative", "")
        if narrative:
            st.markdown(narrative)
            response_parts.append(narrative)

        # Chart
        chart_json = result.get("chart_json")
        if chart_json:
            try:
                fig = pio.from_json(chart_json)
                st.plotly_chart(fig, use_container_width=True)
                msg_data["chart_json"] = chart_json
            except Exception as e:
                st.warning(f"Could not render chart: {e}")

        # SQL transparency
        sql = result.get("genie_sql", "")
        if sql:
            with st.expander("📝 Generated SQL"):
                st.code(sql, language="sql")
            msg_data["sql"] = sql

        # Metadata
        metadata = {
            k: result.get(k)
            for k in ["intent", "genie_status", "genie_row_count", "chart_type",
                       "matched_keywords", "warnings"]
            if result.get(k)
        }
        if metadata:
            with st.expander("ℹ️ Details"):
                st.json(metadata)
            msg_data["metadata"] = metadata

        # Data preview
        data = result.get("genie_data", [])
        if data:
            with st.expander(f"📊 Data Preview ({result.get('genie_row_count', len(data))} rows)"):
                import pandas as pd
                df = pd.DataFrame(data)
                st.dataframe(df.head(100), use_container_width=True)

        # Warnings
        for w in result.get("warnings", []):
            st.warning(w)

        # Error
        if result.get("error"):
            st.error(result["error"])
            response_parts.append(f"Error: {result['error']}")

        msg_data["content"] = "\n\n".join(response_parts) if response_parts else "Processing complete."
        st.session_state.messages.append(msg_data)


# ─── Handle sample question button clicks ───
if "pending_question" in st.session_state:
    question = st.session_state.pending_question
    del st.session_state.pending_question
    process_question(question)

# ─── Chat input ───
if prompt := st.chat_input("Ask a question about healthcare insurance data..."):
    process_question(prompt)
