"""Offline flow: validate, then store without duplicates. No network calls."""

from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tender_watch.models import TenderCreate
from tender_watch.models.extraction_schemas import ContactInfo, TenderDetails
from tender_watch.processing.validator import TenderValidator
from tender_watch.storage import models  # noqa: F401
from tender_watch.storage.database import Base
from tender_watch.storage.repository import TenderRepository


def test_offline_pipeline() -> None:
    details = TenderDetails.model_validate(
        {
            "title": "Supply of Laptops",
            "reference_number": None,
            "department": "Ministry of Examples",
            "location": None,
            "category": None,
            "estimated_budget": None,
            "currency": None,
            "publication_date": None,
            "submission_deadline": date(2027, 1, 15),
            "submission_time": None,
            "bid_security_amount": None,
            "bid_security_percent": None,
            "contact": ContactInfo(name=None, email=None, phone=None),
            "eligibility_criteria": [],
            "required_documents": [],
            "technical_requirements": [],
            "evidence": [],
        }
    )
    result = TenderValidator(today=date(2026, 12, 30)).validate(details, "Supply of Laptops")
    assert result.is_valid

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        repo = TenderRepository(session)
        data = TenderCreate(source="epads", external_id="E2E-1", title="Supply of Laptops")
        assert repo.upsert(data)[1] is True
        assert repo.upsert(data)[1] is False
        assert [row.title for row in repo.list()] == ["Supply of Laptops"]
    engine.dispose()
