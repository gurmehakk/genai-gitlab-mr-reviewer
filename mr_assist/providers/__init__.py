"""Abstract base for LLM providers.

Extend this to plug in any model backend (Gemini, OpenAI, Anthropic, local
Ollama, ��).  The review engine only depends on this interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mr_assist.review import Suggestion


class LLMProvider(ABC):
    """Contract every LLM backend must fulfil."""

    @abstractmethod
    def analyse(
        self,
        system_instruction: str,
        user_prompt: str,
    ) -> list[Suggestion]:
        """Send *system_instruction* + *user_prompt* to the model.

        The implementation must translate the model's structured output
        (function calls, JSON, etc.) into a list of ``Suggestion`` objects.
        """
        ...

