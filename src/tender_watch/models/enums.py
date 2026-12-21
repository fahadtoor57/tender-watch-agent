"""Enums used by Tender Watch Agent."""

from enum import StrEnum


class TenderStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    AWARDED = "awarded"
    CANCELLED = "cancelled"


class TenderCategory(StrEnum):
    GOODS = "goods"
    WORKS = "works"
    SERVICES = "services"
    CONSULTANCY = "consultancy"
    OTHER = "other"
