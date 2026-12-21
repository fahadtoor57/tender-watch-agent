"""Pydantic models for Day 5 extraction.

Models the LLM fills have no defaults and forbid extra keys, so every field is
required in the JSON schema and a missing value must be an explicit null.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProcurementCategory(StrEnum):
    GOODS = "goods"
    WORKS = "works"
    SERVICES = "services"
    CONSULTANCY = "consultancy"


class ContactInfo(StrictModel):
    name: str | None
    email: str | None
    phone: str | None


class Evidence(StrictModel):
    field: str = Field(description="Exact name of the field being supported")
    quote: str = Field(description="Verbatim text copied from the document")


class TenderDetails(StrictModel):
    title: str | None
    reference_number: str | None
    department: str | None
    location: str | None
    category: ProcurementCategory | None
    estimated_budget: float | None
    currency: str | None = Field(description="ISO 4217 code, e.g. PKR")
    publication_date: date | None
    submission_deadline: date | None
    submission_time: str | None = Field(description="24-hour HH:MM")
    bid_security_amount: float | None
    bid_security_percent: float | None
    contact: ContactInfo
    eligibility_criteria: list[str]
    required_documents: list[str]
    technical_requirements: list[str]
    evidence: list[Evidence]


class ChecklistCategory(StrEnum):
    ELIGIBILITY = "eligibility"
    DOCUMENT = "document"
    FINANCIAL = "financial"
    TECHNICAL = "technical"
    SUBMISSION = "submission"


class ChecklistItem(StrictModel):
    requirement: str
    category: ChecklistCategory
    mandatory: bool
    source_quote: str


class Checklist(StrictModel):
    items: list[ChecklistItem]


class SourcedEvidence(BaseModel):
    field: str
    quote: str
    page: int | None  # worked out in code, never by the LLM


class ExtractionResult(BaseModel):
    details: TenderDetails
    sources: list[SourcedEvidence]
    model: str
    prompt_version: str


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class ValidationIssue(BaseModel):
    code: str
    field: str
    severity: Severity
    message: str


class ValidationResult(BaseModel):
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not any(i.severity is Severity.ERROR for i in self.issues)
