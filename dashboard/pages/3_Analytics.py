import pandas as pd
import streamlit as st
from dashboard.data import load_tenders, show_logo

st.set_page_config(page_title="Analytics", layout="wide")
show_logo()
st.title("Analytics")

df = load_tenders()
if df.empty:
    st.info("Charts appear after tenders are collected.")
    st.stop()

left, right = st.columns(2)
charts = [(left, "source", "Tenders by source"), (right, "sector", "Tenders by sector")]
for box, column, title in charts:
    box.subheader(title)
    box.bar_chart(df[column].fillna("Not stated").value_counts())

st.subheader("Score distribution")
bands = pd.cut(
    df["score"].dropna(),
    [-1, 20, 40, 60, 80, 100],
    labels=["0–20", "21–40", "41–60", "61–80", "81–100"],
)
counts = bands.value_counts(sort=False)
counts.index = counts.index.astype(str)
st.bar_chart(counts)
