"""Structured extraction from tender text using the Gemini API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from tender_watch.models.extraction_schemas import (
    Checklist,
    ExtractionResult,
    SourcedEvidence,
    TenderDetails,
)
from tender_watch.processing.validator import find_page

DEFAULT_MODEL = "gemini-3.8-flash"
PROMPT_DIR = Path(__file__).parent / "prompts"
EXTRACT_PROMPT = "extract_v1"
CHECKLIST_PROMPT = "checklist_v1"

T = TypeVar("T", bound=BaseModel)


class ExtractionError(RuntimeError):
    """The model did not return a usable result."""


def _default_client() -> genai.Client:
    # Retry rate limits (common on the free tier) and temporary server errors.
    retry = types.HttpRetryOptions(attempts=5, initial_delay=5.0, max_delay=60.0)
    return genai.Client(
        api_key=os.getenv("LLM_API_KEY"),
        http_options=types.HttpOptions(retry_options=retry),
    )


class LLMExtractor:
    def __init__(
        self,
        client: Any | None = None,
        model: str = DEFAULT_MODEL,
        max_tokens: int = 16000,
        max_attempts: int = 2,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.client = client or _default_client()
        self.model = model
        self.max_tokens = max_tokens
        self.max_attempts = max_attempts

    def extract(self, document: str) -> ExtractionResult:
        details = self._run(EXTRACT_PROMPT, document, TenderDetails)
        sources = [
            SourcedEvidence(field=e.field, quote=e.quote, page=find_page(e.quote, document))
            for e in details.evidence
        ]
        return ExtractionResult(
            details=details,
            sources=sources,
            model=self.model,
            prompt_version=EXTRACT_PROMPT,
        )

    def checklist(self, document: str) -> Checklist:
        return self._run(CHECKLIST_PROMPT, document, Checklist)

    def _run(self, prompt_name: str, document: str, schema: type[T]) -> T:
        if not document.strip():
            raise ValueError("document is empty")

        system = (PROMPT_DIR / f"{prompt_name}.md").read_text(encoding="utf-8")
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
            max_output_tokens=self.max_tokens,
        )
        last_error: Exception | None = None

        for _ in range(self.max_attempts):
            response = self.client.models.generate_content(
                model=self.model,
                contents=f"<document>\n{document}\n</document>",
                config=config,
            )
            if not response.candidates:
                raise ExtractionError("request was blocked by the API")
            reason = response.candidates[0].finish_reason
            if reason != types.FinishReason.STOP:
                raise ExtractionError(f"model stopped early: {reason}")

            try:
                return schema.model_validate_json(response.text or "")
            except ValidationError as exc:
                last_error = exc

        raise ExtractionError(f"invalid output after {self.max_attempts} attempts") from last_error
