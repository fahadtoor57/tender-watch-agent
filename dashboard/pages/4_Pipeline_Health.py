import streamlit as st
from dashboard.data import load_runs, show_logo

st.set_page_config(page_title="Pipeline health", layout="wide")
show_logo()
st.title("Pipeline health")

runs = load_runs()
if runs.empty:
    st.info("No pipeline runs recorded yet.")
    st.stop()

a, b, c, d = st.columns(4)
a.metric("Runs", len(runs))
b.metric("Failed runs", int((runs["status"] == "failed").sum()))
c.metric("OCR pages", int(runs["ocr_pages"].fillna(0).sum()))
d.metric("Recorded API cost (USD)", f"{runs['cost_usd'].fillna(0).sum():.2f}")

failed = runs[runs["status"] == "failed"]
if not failed.empty:
    st.subheader("Failures")
    st.dataframe(failed[["started_at", "stage", "error"]], hide_index=True)

st.subheader("Run log")
st.dataframe(runs, hide_index=True)
