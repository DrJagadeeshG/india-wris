"""HTTP client for the India WRIS API.

Wraps a requests.Session with retries, rate limiting, and the optional API-key
header. The same client services every dataset — only the path and params differ.
"""

from __future__ import annotations

import logging
import time
from typing import Any
from urllib.parse import quote

import requests

from india_water_data.config import Config

logger = logging.getLogger(__name__)


class WrisClient:
    def __init__(self, config: Config | None = None):
        self.config = config or Config.from_env()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": self.config.user_agent,
            }
        )
        if self.config.api_key:
            self.session.headers["X-API-Key"] = self.config.api_key

    def post_dataset(self, path: str, params: dict[str, Any]) -> dict[str, Any] | None:
        """POST to a /Dataset/* endpoint and return parsed JSON, or None on failure.

        WRIS dataset paths contain spaces (e.g. "Ground Water Level"). We URL-encode
        each path segment, preserving forward slashes between them.
        """
        encoded_path = "/".join(quote(seg) for seg in path.split("/"))
        url = f"{self.config.base_url.rstrip('/')}/{encoded_path.lstrip('/')}"

        for attempt in range(1, self.config.max_retries + 1):
            try:
                resp = self.session.post(url, params=params, timeout=self.config.timeout)
            except requests.exceptions.Timeout:
                logger.warning("Timeout (attempt %d/%d) for %s", attempt, self.config.max_retries, url)
            except requests.exceptions.RequestException as exc:
                logger.warning("Request error (attempt %d): %s", attempt, exc)
            else:
                if resp.status_code == 200:
                    try:
                        return resp.json()
                    except ValueError as exc:
                        logger.warning("JSON decode error: %s", exc)
                elif resp.status_code == 404:
                    logger.debug("404 (no data) for %s with %s", path, params)
                    return None
                else:
                    logger.warning("HTTP %s for %s", resp.status_code, url)

            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_delay)

        return None
