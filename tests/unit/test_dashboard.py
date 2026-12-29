"""Day 8 dashboard tests. Uses a temporary database, never data/tenders.db."""

import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).resolve().parents[2] / "dashboard"
sys.path.insert(0, str(DASHBOARD.parent))

PAGES = [
    "app.py",
    "pages/1_Browse_Tenders.py",
    "pages/2_Tender_Detail.py",
    "pages/3_Analytics.py",
    "pages/4_Pipeline_Health.py",
]
# title, category, status, days until deadline
ROWS = [
    ("Computer supply", "GOODS", "OPEN", 3),
    ("Web development", "CONSULTANCY", "OPEN", 20),
    ("Old road works", "WORKS", "OPEN", -2),
    ("Cancelled service", "SERVICES", "CANCELLED", 10),
    ("No deadline notice", "OTHER", "OPEN", None),
]


def use_db(monkeypatch, path, rows):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE tenders (id INTEGER PRIMARY KEY, source, external_id, title,
                  organization, category, status, deadline, url)""")
    for i, (title, category, status, days) in enumerate(rows, 1):
        deadline = None if days is None else str(datetime.now() + timedelta(days=days))
        db.execute(
            "INSERT INTO tenders VALUES (?,?,?,?,?,?,?,?,?)",
            (i, "test", f"T-{i}", title, None, category, status, deadline, None),
        )
    db.commit()
    db.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    sys.modules.pop("dashboard.data", None)
    st.cache_data.clear()
    st.cache_resource.clear()


def run(page):
    at = AppTest.from_file(str(DASHBOARD / page), default_timeout=30).run()
    assert not at.exception, [e.message for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    return at


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("rows", [ROWS, []], ids=["with_data", "empty"])
def test_page_loads(monkeypatch, tmp_path, page, rows):
    use_db(monkeypatch, tmp_path / "t.db", rows)
    run(page)


def test_home_counts(monkeypatch, tmp_path):
    use_db(monkeypatch, tmp_path / "t.db", ROWS)
    metrics = {m.label: m.value for m in run("app.py").metric}
    assert metrics["Total tenders"] == "5"
    assert metrics["Closing within 7 days"] == "1"


def test_browse_filters(monkeypatch, tmp_path):
    use_db(monkeypatch, tmp_path / "t.db", ROWS)
    at = run("pages/1_Browse_Tenders.py")
    assert at.caption[0].value == "3 tenders found"
    at.text_input[0].set_value("web").run()
    assert at.caption[0].value == "1 tenders found"
    at.text_input[0].set_value("").run()
    at.multiselect[0].select("GOODS").run()
    assert at.caption[0].value == "1 tenders found"
    at.multiselect[0].unselect("GOODS").run()
    at.selectbox[0].set_value(7).run()
    assert at.caption[0].value == "1 tenders found"
    at.selectbox[0].set_value("Any time").run()
    at.checkbox[0].check().run()
    assert at.caption[0].value == "5 tenders found"


def test_scores_details_and_runs(monkeypatch, tmp_path):
    path = tmp_path / "t.db"
    use_db(monkeypatch, path, ROWS)
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE tender_scores(id INTEGER PRIMARY KEY, tender_id, score, reason);
    CREATE TABLE extracted_details(id INTEGER PRIMARY KEY, tender_id, data);
    CREATE TABLE tender_documents(id INTEGER PRIMARY KEY, tender_id, url, ocr_used);
    CREATE TABLE pipeline_runs(id INTEGER PRIMARY KEY, started_at, stage, status, error,
                               ocr_pages, cost_usd);
    INSERT INTO tender_scores VALUES (1, 1, 10, 'old'), (2, 1, 90, 'new');
    INSERT INTO extracted_details VALUES (1, 1, '{"required_documents": ["NTN"]}');
    INSERT INTO pipeline_runs VALUES (1, '2026-12-29', 'collect', 'failed', 'x', 0, 0);
    """)
    db.commit()
    db.close()
    st.cache_data.clear()
    metrics = {m.label: m.value for m in run("app.py").metric}
    assert metrics["Open and relevant (60+)"] == "1"
    assert metrics["Pipeline success"] == "0%"
    for page in PAGES[1:]:
        run(page)
