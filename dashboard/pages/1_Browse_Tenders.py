import streamlit as st
from dashboard.components.filters import sidebar_filters
from dashboard.components.tender_card import tender_card
from dashboard.data import load_tenders, show_logo

st.set_page_config(page_title="Browse tenders", layout="wide")
show_logo()
st.title("Browse tenders")

results = sidebar_filters(load_tenders())
st.caption(f"{len(results)} tenders found")
if results.empty:
    st.info("Nothing matches. Clear a filter or include closed tenders.")
    st.stop()

st.download_button(
    "Download as CSV",
    results.drop(columns="details").to_csv(index=False),
    "tenders.csv",
    "text/csv",
)
size = 10
pages = (len(results) - 1) // size + 1
page = st.number_input("Page", 1, pages, 1) if pages > 1 else 1
for _, row in results.iloc[(page - 1) * size : page * size].iterrows():
    tender_card(row, key=f"browse_{row['id']}")
