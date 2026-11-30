"""Application configuration loaded from environment variables.

No secrets are required to run this application; the settings below only control
host/port, logging, and which framework file to load. Values can be supplied via
a local ``.env`` file (see ``.env.example``) or real environment variables.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:  # optional: load a .env file if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("APP_HOST", "0.0.0.0")
    port: int = int(os.getenv("APP_PORT", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "info")
    framework_path: str | None = os.getenv("FRAMEWORK_PATH") or None
    app_title: str = os.getenv("APP_TITLE", "Aged Care Digital Readiness Assessment")

    @property
    def framework(self) -> Path | None:
        return Path(self.framework_path) if self.framework_path else None


def get_settings() -> Settings:
    return Settings()
