"""Retry with exponential backoff."""

import logging
import time
from collections.abc import Callable
from functools import wraps
from typing import Any

log = logging.getLogger(__name__)


def retry(
    exceptions: tuple[type[Exception], ...], attempts: int = 3, base_delay: float = 2.0
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == attempts:
                        raise
                    delay = base_delay * 2 ** (attempt - 1)
                    log.warning("Attempt %d failed (%s); retrying in %.0fs", attempt, exc, delay)
                    time.sleep(delay)

        return wrapper

    return decorator
