from sqlalchemy import select
from sqlalchemy.orm import Session

from tender_watch.models.enums import TenderStatus
from tender_watch.models.schemas import TenderCreate
from tender_watch.storage.models import TenderORM


class TenderRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, tender_id: int) -> TenderORM | None:
        return self.session.get(TenderORM, tender_id)

    def get_by_external_id(self, source: str, external_id: str) -> TenderORM | None:
        stmt = select(TenderORM).where(
            TenderORM.source == source, TenderORM.external_id == external_id
        )
        return self.session.scalars(stmt).first()

    def list(self, status: TenderStatus | None = None, limit: int = 100) -> list[TenderORM]:
        stmt = select(TenderORM).order_by(TenderORM.deadline.asc()).limit(limit)
        if status:
            stmt = stmt.where(TenderORM.status == status)
        return list(self.session.scalars(stmt))

    def upsert(self, data: TenderCreate) -> tuple[TenderORM, bool]:
        """Insert or update by (source, external_id). Returns (row, created)."""
        values = data.model_dump(mode="python")
        values["url"] = str(data.url) if data.url else None

        existing = self.get_by_external_id(data.source, data.external_id)
        if existing:
            for key, value in values.items():
                setattr(existing, key, value)
            self.session.flush()
            return existing, False

        row = TenderORM(**values)
        self.session.add(row)
        self.session.flush()
        return row, True

    def delete(self, tender_id: int) -> bool:
        row = self.get(tender_id)
        if not row:
            return False
        self.session.delete(row)
        return True
