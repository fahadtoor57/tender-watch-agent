from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from tender_watch.models.enums import TenderCategory, TenderStatus


class TenderBase(BaseModel):
    source: str = Field(..., description="Portal the tender came from, e.g. 'ppra'")
    external_id: str = Field(..., description="ID on the source portal")
    title: str
    description: str | None = None
    organization: str | None = None
    category: TenderCategory = TenderCategory.OTHER
    status: TenderStatus = TenderStatus.OPEN
    estimated_value: Decimal | None = None
    currency: str = "PKR"
    published_at: datetime | None = None
    deadline: datetime | None = None
    url: HttpUrl | None = None


class TenderCreate(TenderBase):
    pass


class Tender(TenderBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
