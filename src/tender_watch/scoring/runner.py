"""Score open tenders and save the results to the database."""

import logging
import os
import sys
from datetime import UTC, datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from tender_watch.config import get_settings
from tender_watch.logging_setup import setup_logging
from tender_watch.models.enums import TenderStatus
from tender_watch.scoring import (
    FeedbackStore,
    LLMScorer,
    TenderInput,
    load_profile,
    score_tender,
)
from tender_watch.scoring.urgency import get_urgency
from tender_watch.storage.models import PipelineRunORM, TenderORM, TenderScoreORM

logger = logging.getLogger(__name__)


def run(limit: int = 5) -> None:
    """Score up to `limit` open tenders, nearest deadline first. 0 means all."""
    load_dotenv()
    setup_logging(get_settings().logging)
    engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///data/tenders.db"))
    profile = load_profile()
    scorer, feedback = LLMScorer(), FeedbackStore()
    started = datetime.now(UTC)
    methods: dict[str, int] = {}
    error: str | None = None

    try:
        with Session(engine) as session:
            query = (
                select(TenderORM)
                .where(TenderORM.status == TenderStatus.OPEN)
                .order_by(TenderORM.deadline)
            )
            tenders = [t for t in session.scalars(query) if not get_urgency(t.deadline).is_closed]
            for tender in tenders[: limit or None]:
                category = str(tender.category.value)
                result = score_tender(
                    TenderInput(
                        tender_number=tender.external_id,
                        title=tender.title,
                        organization=tender.organization,
                        category=None if category == "other" else category,
                        scope=tender.description,
                        closing_date=tender.deadline,
                    ),
                    profile,
                    scorer,
                    feedback,
                )
                reason = result.reason
                if result.method == "keyword_fallback":
                    reason = f"Keyword match only: {reason}"
                session.add(
                    TenderScoreORM(tender_id=tender.id, score=result.score, reason=reason[:500])
                )
                session.commit()
                methods[result.method] = methods.get(result.method, 0) + 1
    except Exception as exc:
        logger.exception("Scoring failed")
        error = str(exc)

    with Session(engine) as session:
        session.add(
            PipelineRunORM(
                started_at=started,
                stage="score",
                status="failed" if error else "success",
                error=error,
            )
        )
        session.commit()

    print(f"Scored {sum(methods.values())} tenders: {methods}")
    if error:
        sys.exit(error)


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
