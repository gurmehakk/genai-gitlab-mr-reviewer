"""Centralised configuration loader.

Reads ``example.env`` / ``.env`` for secrets and ``prompts.yaml`` for review
prompt profiles.  Everything is exposed through simple module-level helpers so
the rest of the code never touches file I/O directly.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# ── bootstrap ────────────────────────────────────────────────────────────────

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = _PROJECT_ROOT / ".env"

load_dotenv(_ENV_PATH)


def env(key: str, default: str | None = None) -> str:
    """Return an environment variable or *default*; raise if missing."""
    val = os.environ.get(key, default)
    if val is None:
        raise RuntimeError(f"Missing required environment variable: {key}")
    return val


# ── prompt config ────────────────────────────────────────────────────────────

def load_prompts(path: Path | None = None) -> dict[str, Any]:
    """Load and return the prompts YAML as a plain dict."""
    resolved = path or _PROJECT_ROOT / "prompts.yaml"
    with open(resolved) as fh:
        return yaml.safe_load(fh)


_PROMPTS_CACHE: dict[str, Any] | None = None


def get_prompts() -> dict[str, Any]:
    global _PROMPTS_CACHE
    if _PROMPTS_CACHE is None:
        _PROMPTS_CACHE = load_prompts()
    return _PROMPTS_CACHE  # type: ignore[return-value]

