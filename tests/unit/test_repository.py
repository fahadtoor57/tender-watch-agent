from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from tender_watch.models import TenderCreate
from tender_watch.storage import models  # noqa: F401
from tender_watch.storage.database import Base
from tender_watch.storage.repository import TenderRepository


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = create_engine("sqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)
        yield engine
    finally:
        engine.dispose()  # closes the pooled SQLite connection


def test_upsert_creates_then_updates(engine: Engine) -> None:
    with Session(engine) as session:
        repo = TenderRepository(session)
        data = TenderCreate(source="ppra", external_id="T-001", title="Supply of laptops")

        row, created = repo.upsert(data)
        assert created is True

        data.title = "Supply of laptops (revised)"
        row2, created2 = repo.upsert(data)
        assert created2 is False
        assert row2.id == row.id
        assert row2.title == "Supply of laptops (revised)"
