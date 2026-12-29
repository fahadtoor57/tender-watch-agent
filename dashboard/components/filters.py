import pandas as pd
import streamlit as st


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    with st.sidebar:
        search = st.text_input("Search title, organization or number")
        categories = st.multiselect("Category", sorted(df["category"].dropna().unique()))
        locations = st.multiselect("Location", sorted(df["location"].dropna().unique()))
        days = st.selectbox(
            "Closing within",
            ["Any time", 3, 7, 14, 30],
            format_func=lambda d: d if isinstance(d, str) else f"{d} days",
        )
        min_score = st.slider("Minimum score", 0, 100, 0)
        show_closed = st.checkbox("Include closed tenders")

    out = df if show_closed else df[df["is_open"]]
    if search:
        haystack = (
            out["title"].fillna("")
            + " "
            + out["organization"].fillna("")
            + " "
            + out["tender_number"].fillna("")
        )
        out = out[haystack.str.contains(search, case=False, regex=False)]
    if categories:
        out = out[out["category"].isin(categories)]
    if locations:
        out = out[out["location"].isin(locations)]
    if days != "Any time":
        out = out[out["is_open"] & (out["days_left"] <= days)]
    if min_score:
        out = out[out["score"] >= min_score]
    return out.sort_values(["score", "days_left"], ascending=[False, True])
