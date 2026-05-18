from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - Docker installs this through requirements.
    load_dotenv = None


if load_dotenv:
    load_dotenv()


@dataclass(frozen=True)
class AppSettings:
    serpzilla_login: str = ""
    serpzilla_api_token: str = ""
    serpzilla_project_id: int | None = None
    serpzilla_url_id: int | None = None

    @property
    def api_token_configured(self) -> bool:
        return bool(self.serpzilla_api_token)


def get_settings() -> AppSettings:
    return AppSettings(
        serpzilla_login=os.getenv("SERPZILLA_LOGIN", "").strip(),
        serpzilla_api_token=os.getenv("SERPZILLA_API_TOKEN", "").strip(),
        serpzilla_project_id=_read_int_env("SERPZILLA_PROJECT_ID"),
        serpzilla_url_id=_read_int_env("SERPZILLA_URL_ID"),
    )


def _read_int_env(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None
