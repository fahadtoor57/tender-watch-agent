"""Polite HTTP client: robots.txt, rate limit, timeout, retries."""

import logging
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

from tender_watch.utils.retry import retry

log = logging.getLogger(__name__)
USER_AGENT = "TenderWatchBot/0.1 (student project)"


class TransientHTTPError(Exception):
    """429 or 5xx: worth retrying."""


class HttpClient:
    def __init__(self, min_interval: float = 3.0, timeout: float = 30.0) -> None:
        self.min_interval = min_interval
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last = 0.0
        self._robots: dict[str, RobotFileParser] = {}

    def _throttle(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def _allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        host = f"{parts.scheme}://{parts.netloc}"
        if host not in self._robots:
            parser = RobotFileParser()
            self._throttle()
            response = self.session.get(f"{host}/robots.txt", timeout=self.timeout)
            if response.status_code >= 500:
                raise TransientHTTPError(f"robots.txt returned {response.status_code}")
            if response.status_code in (401, 403):
                parser.parse(["User-agent: *", "Disallow: /"])
            else:
                parser.parse(response.text.splitlines() if response.ok else [])
            self._robots[host] = parser
        return self._robots[host].can_fetch(USER_AGENT, url)

    @retry((requests.ConnectionError, requests.Timeout, TransientHTTPError))
    def get(self, url: str) -> requests.Response:
        if not self._allowed(url):
            raise PermissionError(f"robots.txt disallows {url}")
        self._throttle()
        response = self.session.get(url, timeout=self.timeout)
        if response.status_code == 429 or response.status_code >= 500:
            raise TransientHTTPError(f"{response.status_code} for {url}")
        response.raise_for_status()
        return response
