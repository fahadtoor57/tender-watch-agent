from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tender_watch.models import TenderCreate
from tender_watch.storage import models  # noqa: F401
from tender_watch.storage.database import Base
from tender_watch.storage.repository import TenderRepository


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def make(external_id: str) -> TenderCreate:
    return TenderCreate(source="epads", external_id=external_id, title="Laptops")


def test_same_tender_saved_once(session: Session) -> None:
    repo = TenderRepository(session)
    assert repo.upsert(make("TEST-1"))[1] is True
    assert repo.upsert(make("TEST-1"))[1] is False
    assert len(repo.list()) == 1


def test_different_number_is_new(session: Session) -> None:
    repo = TenderRepository(session)
    repo.upsert(make("TEST-1"))
    assert repo.upsert(make("TEST-2"))[1] is True
    assert len(repo.list()) == 2
