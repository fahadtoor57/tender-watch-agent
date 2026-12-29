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
        engine.dispose()  # runs even when the test fails


def test_repository_crud(engine: Engine) -> None:
    with Session(engine) as session:
        repo = TenderRepository(session)

        data = TenderCreate(
            source="epads",
            external_id="TEST-001",
            title="Supply of laptops",
        )

        # CREATE
        row, created = repo.upsert(data)
        session.commit()

        assert created is True
        assert row.id is not None

        tender_id = row.id

        # READ
        found = repo.get(tender_id)
        assert found is not None
        assert found.title == "Supply of laptops"

        # UPDATE
        updated_data = data.model_copy(update={"title": "Supply of laptops revised"})
        updated, created = repo.upsert(updated_data)
        session.commit()

        assert created is False
        assert updated.title == "Supply of laptops revised"

        # READ BY EXTERNAL ID
        found = repo.get_by_external_id("epads", "TEST-001")
        assert found is not None
        assert found.title == "Supply of laptops revised"

        # DELETE
        deleted = repo.delete(tender_id)
        session.commit()

        assert deleted is True
        assert repo.get(tender_id) is None

        # DELETE NON-EXISTING RECORD
        assert repo.delete(tender_id) is False
