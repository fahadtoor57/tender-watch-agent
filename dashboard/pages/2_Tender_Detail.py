import json

import pandas as pd
import streamlit as st
from dashboard.components.tender_card import deadline_label
from dashboard.data import load_tenders, show_logo

st.set_page_config(page_title="Tender detail", layout="wide")
show_logo()
st.title("Tender detail")

df = load_tenders()
if df.empty:
    st.info("No tenders in the database yet.")
    st.stop()

ids = df["id"].tolist()
current = st.session_state.get("tender_id")
chosen = st.selectbox(
    "Tender",
    ids,
    index=ids.index(current) if current in ids else 0,
    format_func=lambda i: df.loc[df["id"] == i, "title"].iloc[0],
)
st.session_state["tender_id"] = chosen
row = df[df["id"] == chosen].iloc[0]

st.header(row["title"])
a, b, c = st.columns(3)
a.metric("Score", "–" if pd.isna(row["score"]) else int(row["score"]))
b.metric("Deadline", deadline_label(row))
ocr = "Unknown" if pd.isna(row["ocr_used"]) else ("Yes" if row["ocr_used"] else "No")
c.metric("OCR used", ocr)
if pd.notna(row["reason"]):
    st.info(row["reason"])

links = [("Open original document", "document_url"), ("Open portal page", "detail_url")]
for label, column in links:
    if str(row[column]).startswith(("http://", "https://")):
        st.link_button(label, row[column])

try:
    raw_details = row["details"]
    details = json.loads(raw_details) if isinstance(raw_details, str) else raw_details
except json.JSONDecodeError:
    details = None
if not isinstance(details, dict) or not details:
    st.warning("No extracted details yet. Run the extraction step for this tender.")
    st.stop()

fields, checklist, raw = st.tabs(["Details", "Bid checklist", "Raw JSON"])
with fields:
    for name, value in details.items():
        if isinstance(value, list):
            value = ", ".join(map(str, value))
        st.markdown(f"**{name.replace('_', ' ').capitalize()}**")
        st.text("Not stated" if value in (None, "") else str(value))
with checklist:
    items = [
        *(details.get("required_documents") or []),
        *(details.get("eligibility_criteria") or []),
    ]
    if not items:
        st.write("No requirements were extracted. Check the original document.")
    for n, item in enumerate(items):
        st.checkbox(str(item), key=f"check_{chosen}_{n}")
with raw:
    st.json(details)
