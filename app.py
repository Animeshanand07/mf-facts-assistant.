"""Streamlit UI.  Run:  streamlit run app.py"""
from __future__ import annotations
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from mf_assistant.assistant import Assistant  # noqa: E402
from mf_assistant.config import AMC_NAME, CHUNKS_FILE, DISCLAIMER, EXAMPLE_QUESTIONS, PRODUCT_NAME, SCHEMES, WELCOME  # noqa: E402
from mf_assistant.retriever import Retriever  # noqa: E402

st.set_page_config(page_title="MF Facts Assistant", page_icon="📘", layout="centered")


@st.cache_resource
def load_assistant() -> Assistant:
    return Assistant(Retriever.from_file(CHUNKS_FILE))


st.title("📘 MF Facts Assistant")
st.caption(f"Built for the {PRODUCT_NAME} milestone · Independent project, not affiliated with {PRODUCT_NAME} or {AMC_NAME}")
st.info(f"**{DISCLAIMER}** Answers come only from official HDFC Mutual Fund, SEBI and AMFI pages.")
st.write(WELCOME)

with st.sidebar:
    st.subheader("Scope")
    st.write(f"**AMC:** {AMC_NAME}")
    for s in SCHEMES.values():
        st.write(f"• {s['name']}")
    st.caption("Expense ratios are for the Direct Plan unless stated. No returns, no advice, no personal data.")

if not CHUNKS_FILE.exists():
    st.error("No source data yet. Run `python -m mf_assistant.ingest` first.")
    st.stop()

assistant = load_assistant()
if "history" not in st.session_state:
    st.session_state.history = []  # kept only in this browser session, never saved

st.write("**Try one:**")
cols = st.columns(len(EXAMPLE_QUESTIONS))
clicked = None
for col, q in zip(cols, EXAMPLE_QUESTIONS):
    if col.button(q, use_container_width=True):
        clicked = q

for role, text in st.session_state.history:
    with st.chat_message(role):
        st.markdown(text)

question = st.chat_input("Ask a factual question, e.g. 'Minimum SIP for HDFC Mid Cap Fund?'") or clicked
if question:
    reply = assistant.ask(question)
    shown_q = "_[message hidden: it contained personal details]_" if reply.kind == "pii" else question
    st.session_state.history.append(("user", shown_q))
    st.session_state.history.append(("assistant", reply.render()))
    st.rerun()
