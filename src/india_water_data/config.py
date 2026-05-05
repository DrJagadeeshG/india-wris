"""Runtime configuration loaded from env / .env / explicit overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://indiawris.gov.in"
DEFAULT_USER_AGENT = "india-water-data/0.1.0"


@dataclass
class Config:
    base_url: str = DEFAULT_BASE_URL
    api_key: str | None = None
    user_agent: str = DEFAULT_USER_AGENT
    request_delay: float = 2.0
    timeout: float = 60.0
    max_retries: int = 3
    retry_delay: float = 5.0
    page_size: int = 1000
    data_dir: Path = Path("./data")
    # AI features (optional)
    ai_provider: str | None = None
    ai_model: str | None = None
    ai_api_key: str | None = None

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            base_url=os.getenv("WRIS_BASE_URL", DEFAULT_BASE_URL),
            api_key=os.getenv("WRIS_API_KEY") or None,
            user_agent=os.getenv("WRIS_USER_AGENT", DEFAULT_USER_AGENT),
            request_delay=float(os.getenv("WRIS_REQUEST_DELAY", "2")),
            timeout=float(os.getenv("WRIS_TIMEOUT", "60")),
            max_retries=int(os.getenv("WRIS_MAX_RETRIES", "3")),
            retry_delay=float(os.getenv("WRIS_RETRY_DELAY", "5")),
            page_size=int(os.getenv("WRIS_PAGE_SIZE", "1000")),
            data_dir=Path(os.getenv("WRIS_DATA_DIR", "./data")),
            ai_provider=os.getenv("AI_PROVIDER") or None,
            ai_model=os.getenv("AI_MODEL") or None,
            ai_api_key=os.getenv("AI_API_KEY") or None,
        )
