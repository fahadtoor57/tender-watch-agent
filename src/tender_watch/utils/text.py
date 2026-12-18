"""Text normalization and language detection."""

import re
import unicodedata

_URDU = re.compile(r"[\u0600-\u06FF]")


def clean(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(unicodedata.normalize("NFKC", text).split())


def detect_language(text: str) -> str:
    urdu = len(_URDU.findall(text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if urdu and latin:
        return "mixed"
    return "ur" if urdu else "en"
