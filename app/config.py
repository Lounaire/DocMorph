"""Paths used by the application, independent of the working directory."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

import os

MAX_MARKDOWN_BYTES = int(os.getenv("DOCMORPH_MAX_MARKDOWN_BYTES", "1000000"))
ALLOW_HTML = os.getenv("DOCMORPH_ALLOW_HTML", "false").lower() in ("true", "1", "yes")
ALLOW_REMOTE_IMAGES = os.getenv("DOCMORPH_ALLOW_REMOTE_IMAGES", "false").lower() in (
    "true",
    "1",
    "yes",
)
THEMES_DIR = STATIC_DIR / "themes"


def rate_per_minute(name: str, default: str) -> int:
    value = os.getenv(name, default)
    amount, separator, unit = value.partition("/")
    if (
        separator != "/"
        or unit != "minute"
        or not amount.isdecimal()
        or int(amount) < 1
    ):
        raise ValueError(f"{name} must be a positive number followed by /minute")
    return int(amount)


RATE_LIMIT_PREVIEW = rate_per_minute("DOCMORPH_RATE_LIMIT_PREVIEW", "120/minute")
RATE_LIMIT_CONVERT = rate_per_minute("DOCMORPH_RATE_LIMIT_CONVERT", "30/minute")
