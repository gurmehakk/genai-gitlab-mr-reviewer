"""Utilities for enriching MR context before sending to the LLM."""

from __future__ import annotations

from pathlib import Path


def load_style_guide(path: str | Path | None) -> str:
    """Read a style-guide file; return empty string if absent or unset."""
    if not path:
        return ""
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return ""

