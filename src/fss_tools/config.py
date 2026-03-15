from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application configuration loaded from environment variables."""

    fss_api_key: str
    fss_base_url: str = "https://api.fss.or.kr"
    output_format: str = "table"

    @property
    def has_api_key(self) -> bool:
        return bool(self.fss_api_key)


def get_settings() -> Settings:
    """Read configuration from environment.

    Reads:
      - FSS_API_KEY
      - FSS_BASE_URL
      - OUTPUT_FORMAT
    """

    return Settings(
        fss_api_key=os.getenv("FSS_API_KEY", ""),
        fss_base_url=os.getenv("FSS_BASE_URL", "https://api.fss.or.kr"),
        output_format=os.getenv("OUTPUT_FORMAT", "table").lower() or "table",
    )
