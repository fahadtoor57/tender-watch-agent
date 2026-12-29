"""Reusable tender card and deadline label."""

import pandas as pd
import streamlit as st


def deadline_label(row: pd.Series) -> str:
    """Return a short description of the time left before the deadline."""
    if pd.isna(row["days_left"]):
        return "Deadline not stated"
    if not row["is_open"]:
        return "Closed"
    days = int(row["days_left"])
    if days == 0:
        return "Closes today"
    return f"{days} day{'s' if days != 1 else ''} left"


def tender_card(row: pd.Series, key: str) -> None:
    """Show one tender with its score, deadline and a details button."""
    with st.container(border=True):
        left, right = st.columns([5, 1])
        left.subheader(row["title"])
        organization = row["organization"] or "Unknown organization"
        location = row["location"] or "location not stated"
        left.text(f"{organization}, {location}")
        right.metric("Score", "–" if pd.isna(row["score"]) else int(row["score"]))

        color = "red" if row["urgent"] else "gray"
        st.markdown(f":{color}[**{deadline_label(row)}**]")
        if pd.notna(row["reason"]):
            st.text(row["reason"])

        if st.button("View details", key=key):
            st.session_state["tender_id"] = int(row["id"])
            st.switch_page("pages/2_Tender_Detail.py")
