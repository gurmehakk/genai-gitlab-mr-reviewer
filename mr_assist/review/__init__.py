"""Structured data models used across the review pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SuggestionKind(str, Enum):
    GENERAL = "general"
    INLINE = "inline"


@dataclass
class Suggestion:
    """One review observation produced by the LLM."""

    kind: SuggestionKind
    category: str  # e.g. "Code Quality", "Security"
    body: str  # the actual comment text

    # only relevant when kind == INLINE
    old_path: str = ""
    new_path: str = ""
    new_line: int = 0

    def format_comment(self) -> str:
        return f"**{self.category}**\n\n{self.body}"


@dataclass
class MergeRequestContext:
    """Everything the LLM needs to review a single MR."""

    project_id: int
    mr_iid: int
    title: str
    description: str
    diff_text: str
    file_contents: dict[str, str] = field(default_factory=dict)
    raw_api_payload: dict[str, Any] = field(default_factory=dict, repr=False)

    def to_prompt_text(self, style_guide: str = "") -> str:
        """Serialise the context into a single string for the LLM."""
        parts: list[str] = []
        if style_guide:
            parts.append(f"## Project Style Guide\n{style_guide}\n")
        parts.append(f"## MR Title\n{self.title}\n")
        parts.append(f"## MR Description\n{self.description}\n")
        parts.append(f"## Diff\n{self.diff_text}\n")
        if self.file_contents:
            parts.append("## Full File Contents (for cross-reference)\n")
            for path, content in self.file_contents.items():
                parts.append(f"### {path}\n```\n{content}\n```\n")
        return "\n".join(parts)

