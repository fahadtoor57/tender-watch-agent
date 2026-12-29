"""All database access for the dashboard."""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from sqlalchemy import Engine, create_engine, inspect, text

DB_URL = os.getenv("DATABASE_URL", "sqlite:///data/tenders.db")

# location and sector are not stored in the tenders table yet
TENDER_SQL = """
SELECT id, external_id AS tender_number, title, organization, category, status,
       source, deadline AS closing_at, url AS detail_url,
       NULL AS location, NULL AS sector
FROM tenders
"""

# table name -> {column in that table: column used by the dashboard}
EXTRA_TABLES = {
    "tender_scores": {"score": "score", "reason": "reason"},
    "extracted_details": {"data": "details"},
    "tender_documents": {"url": "document_url", "ocr_used": "ocr_used"},
}
RUN_COLUMNS = ["started_at", "stage", "status", "error", "ocr_pages", "cost_usd"]


def show_logo() -> None:
    st.logo(str(Path(__file__).parent / "logo.svg"))


@st.cache_resource
def engine() -> Engine:
    return create_engine(DB_URL)


def query(sql: str) -> pd.DataFrame:
    try:
        with engine().connect() as conn:
            return pd.read_sql(text(sql), conn)
    except Exception as exc:
        st.error(f"Could not read the database. Check DATABASE_URL and the schema.\n\n{exc}")
        st.stop()


def has_table(name: str) -> bool:
    return bool(inspect(engine()).has_table(name))


def add_latest(df: pd.DataFrame, table: str, columns: dict[str, str]) -> pd.DataFrame:
    """Attach the newest row of `table` to each tender, if the table exists."""
    if not has_table(table):
        return df.assign(**{name: None for name in columns.values()})
    names = ", ".join(columns)
    rows = query(f"SELECT tender_id, {names} FROM {table} ORDER BY id")
    latest = rows.drop_duplicates("tender_id", keep="last").rename(columns=columns)
    return df.merge(latest, how="left", left_on="id", right_on="tender_id").drop(
        columns="tender_id"
    )


@st.cache_data(ttl=60)
def load_tenders() -> pd.DataFrame:
    df = query(TENDER_SQL)
    for table, columns in EXTRA_TABLES.items():
        df = add_latest(df, table, columns)
    # Show missing text as None rather than "nan"
    for column in ["tender_number", "title", "organization", "category", "source", "detail_url"]:
        df[column] = df[column].astype(object).where(df[column].notna(), None)
    now = datetime.now(ZoneInfo("Asia/Karachi")).replace(tzinfo=None)
    df["closing_at"] = pd.to_datetime(df["closing_at"], errors="coerce")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["days_left"] = (df["closing_at"].dt.normalize() - pd.Timestamp(now).normalize()).dt.days
    ended = df["status"].astype(str).str.lower().isin(["closed", "cancelled", "awarded"])
    df["is_open"] = (df["closing_at"].isna() | (df["closing_at"] >= now)) & ~ended
    df["urgent"] = df["is_open"] & (df["days_left"] <= 7)
    return df


@st.cache_data(ttl=60)
def load_runs() -> pd.DataFrame:
    if not has_table("pipeline_runs"):
        return pd.DataFrame(columns=RUN_COLUMNS)
    return query("SELECT * FROM pipeline_runs ORDER BY started_at DESC")
