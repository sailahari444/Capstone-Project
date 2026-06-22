"""Streamlit UI for the copilot. Run:  streamlit run ui/streamlit_app.py
Talks to the FastAPI backend over HTTP.
"""
import os

import requests
import streamlit as st

API = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Ops Policy & Metrics Copilot", layout="wide")
st.title("Operational Policy & Metrics Copilot")

tab_ask, tab_search, tab_ingest, tab_crud = st.tabs(
    ["Ask", "Search", "Ingest", "Incidents"]
)

with tab_ingest:
    st.subheader("Ingest data")
    st.caption("Drop your provided files into the backend's data/ folder, or upload here.")
    uploaded = st.file_uploader(
        "Upload PDFs / incidents.csv / domain_lexicon.json",
        accept_multiple_files=True,
    )
    if st.button("Ingest"):
        with st.spinner("Ingesting..."):
            if uploaded:
                files = [("files", (f.name, f.getvalue())) for f in uploaded]
                r = requests.post(f"{API}/ingest/upload", files=files, timeout=600)
            else:
                r = requests.post(f"{API}/ingest", timeout=600)
        st.json(r.json())

with tab_search:
    st.subheader("Vector search")
    q = st.text_input("Query", "Sev-1 acknowledgement target")
    k = st.slider("Top K", 1, 15, 5)
    if st.button("Search"):
        r = requests.get(f"{API}/search", params={"q": q, "k": k}, timeout=120)
        data = r.json()
        st.caption(f"Normalized: {data['normalized_query']}")
        for c in data["results"]:
            st.markdown(
                f"**{c['filename']} · p.{c['page']} · para.{c['para_idx']}** "
                f"— score `{c['score']}`"
            )
            st.write(c["text"])
            st.divider()

with tab_ask:
    st.subheader("Ask")
    default_q = (
        "What is the target acknowledgement time for Sev-1 per policy, "
        "and did we meet it last week? Provide the policy citation and the "
        "metric calculation."
    )
    question = st.text_area("Question", default_q, height=90)
    if st.button("Ask", type="primary"):
        r = requests.post(f"{API}/ask", json={"question": question}, timeout=180)
        d = r.json()

        if d["refused"]:
            st.error(f"Refused: {d['refusal_reason']}")
        else:
            st.metric("Confidence", d["confidence"])
            st.caption(f"Route: {d['route']} · Normalized: {d['normalized_question']}")

            st.markdown("### Answer")
            st.write(d["answer"])

            if d.get("sql_evidence"):
                st.markdown("### SQL executed")
                st.code(d["sql_evidence"]["sql"], language="sql")
                st.json(d["sql_evidence"]["result"])

            if d.get("citations"):
                st.markdown("### Retrieved evidence (clickable provenance)")
                for c in d["citations"]:
                    with st.expander(
                        f"{c['filename']} · p.{c['page']} · para.{c['para_idx']} "
                        f"· score {c['score']}"
                    ):
                        st.write(c["text"])

with tab_crud:
    st.subheader("Incidents (business records)")
    if st.button("Refresh list"):
        r = requests.get(f"{API}/incidents", params={"limit": 50}, timeout=60)
        st.dataframe(r.json())
    with st.expander("Create incident"):
        sev = st.text_input("Severity", "Sev-1", key="c_sev")
        title = st.text_input("Title", "", key="c_title")
        ttack = st.number_input("time_to_ack_mins", value=0.0, key="c_ttack")
        if st.button("Create", key="c_btn"):
            r = requests.post(
                f"{API}/incidents",
                json={"severity": sev, "title": title, "time_to_ack_mins": ttack},
                timeout=60,
            )
            st.json(r.json())
