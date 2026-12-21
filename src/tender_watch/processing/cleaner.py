"""Normalise extracted text without damaging Urdu."""

import re
import unicodedata

# ZWNJ and ZWJ affect Urdu letter joining, so they are kept.
KEEP = {"\n", "\t", "\u200c", "\u200d"}


def clean(text: str) -> str:
    # Turn compatibility characters (ligatures, Arabic presentation forms) into standard ones.
    text = unicodedata.normalize("NFKC", text)
    # Drop control and other invisible characters, except those in KEEP.
    text = "".join(c for c in text if c in KEEP or unicodedata.category(c)[0] != "C")
    # Collapse repeated spaces and tabs.
    text = re.sub(r"[ \t]+", " ", text)
    # Remove spaces around line breaks.
    text = re.sub(r" ?\n ?", "\n", text)
    # Allow at most one blank line in a row.
    return re.sub(r"\n{3,}", "\n\n", text).strip()
