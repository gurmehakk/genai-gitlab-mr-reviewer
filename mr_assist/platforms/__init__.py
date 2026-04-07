"""Abstract base for git hosting platforms.

Extend this to support GitHub, Bitbucket, Gitea, etc.  The CLI and review
engine only depend on this interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mr_assist.review import MergeRequestContext, Suggestion


class GitPlatform(ABC):
    """Contract every git hosting backend must fulfil."""

    @abstractmethod
    def fetch_mr(self, project_id: int, mr_iid: int, fetch_files: bool = True) -> MergeRequestContext:
        """Retrieve diff, metadata and optionally full file contents."""
        ...

    @abstractmethod
    def fetch_open_reviews(self) -> list[tuple[int, int]]:
        """Return ``(project_id, mr_iid)`` pairs assigned to the current user."""
        ...

    @abstractmethod
    def post_draft_note(
        self, project_id: int, mr_iid: int, suggestion: Suggestion, raw_mr: dict
    ) -> None:
        """Create one draft / pending note on the MR."""
        ...

    @abstractmethod
    def publish_drafts(self, project_id: int, mr_iid: int) -> None:
        """Batch-publish all pending draft notes."""
        ...

    @abstractmethod
    def resolve_url(self, url: str) -> tuple[int, int]:
        """Parse a web URL into ``(project_id, mr_iid)``."""
        ...

