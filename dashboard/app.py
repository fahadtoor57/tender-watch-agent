"""Tender Watch dashboard: home page."""

import streamlit as st

from dashboard.components.tender_card import tender_card
from dashboard.data import load_runs, load_tenders, show_logo

st.set_page_config(page_title="Tender Watch", page_icon="📋", layout="wide")
show_logo()
st.title("Tender Watch")

df, runs = load_tenders(), load_runs()
open_df = df[df["is_open"]]
success = f"{(runs['status'] == 'success').mean():.0%}" if len(runs) else "–"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total tenders", len(df))
c2.metric("Open and relevant (60+)", int((open_df["score"] >= 60).sum()))
c3.metric("Closing within 7 days", int(df["urgent"].sum()))
c4.metric("Pipeline success", success)

st.header("Best matches right now")
top = open_df.sort_values(["score", "days_left"], ascending=[False, True]).head(3)
if top.empty:
    st.info("No open tenders yet. Run the collection pipeline, then refresh.")
for _, row in top.iterrows():
    tender_card(row, key=f"home_{row['id']}")
