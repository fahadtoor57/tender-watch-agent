"""Minimal client for Datalab's /api/v1/convert endpoint."""

import os
import time
from typing import Any

import requests

API_URL = "https://www.datalab.to/api/v1/convert"


class DatalabError(RuntimeError):
    pass


class DatalabClient:
    def __init__(
        self,
        api_key: str | None = None,
        mode: str = "balanced",
        timeout: float = 300,
        poll_interval: float = 2,
    ):
        self.api_key = api_key or os.getenv("DATALAB_API_KEY")
        self.mode = mode
        self.timeout = timeout
        self.poll_interval = poll_interval

    def ocr(self, pdf: bytes) -> str:
        if not self.api_key:
            raise DatalabError("DATALAB_API_KEY is not set")
        headers = {"X-API-Key": self.api_key}
        submitted = self._json(
            requests.post(
                API_URL,
                headers=headers,
                timeout=60,
                files={"file": ("page.pdf", pdf, "application/pdf")},
                data={"output_format": "markdown", "mode": self.mode},
            )
        )
        check_url = submitted.get("request_check_url")
        if not check_url:
            raise DatalabError(submitted.get("error") or "No request_check_url returned")

        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            result = self._json(requests.get(check_url, headers=headers, timeout=60))
            if result.get("status") == "failed" or result.get("success") is False:
                raise DatalabError(result.get("error") or "Conversion failed")
            if result.get("status") == "complete":
                if result.get("result_url"):  # large results are downloaded separately
                    extra = self._json(requests.get(result["result_url"], timeout=60))
                    result = {**extra, **{k: v for k, v in result.items() if v is not None}}
                if result.get("success") is False or "markdown" not in result:
                    raise DatalabError(result.get("error") or "No markdown in result")
                return str(result["markdown"])
            time.sleep(self.poll_interval)
        raise DatalabError("Timed out waiting for Datalab")

    @staticmethod
    def _json(response: requests.Response) -> dict[str, Any]:
        if not response.ok:
            raise DatalabError(f"HTTP {response.status_code}: {response.text[:200]}")
        data: dict[str, Any] = response.json()
        return data
