"""Google Gemini provider using the ``google-genai`` SDK (v1+)."""

from __future__ import annotations

from google import genai
from google.genai import types

from mr_assist.config import env
from mr_assist.providers import LLMProvider
from mr_assist.review import Suggestion, SuggestionKind

# ── tool declarations (Gemini function-calling) ─────────────────────────────

_INLINE_COMMENT_DECL = types.FunctionDeclaration(
    name="post_inline_comment",
    description="Post a review comment on a specific line in the diff.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "category": types.Schema(
                type=types.Type.STRING,
                description="Short label, e.g. 'Code Quality', 'Security'.",
            ),
            "body": types.Schema(
                type=types.Type.STRING,
                description="Full comment with explanation and suggestion.",
            ),
            "old_path": types.Schema(
                type=types.Type.STRING,
                description="File path before the change.",
            ),
            "new_path": types.Schema(
                type=types.Type.STRING,
                description="File path after the change.",
            ),
            "new_line": types.Schema(
                type=types.Type.INTEGER,
                description="Line number on the NEW side of the diff.",
            ),
        },
        required=["category", "body", "old_path", "new_path", "new_line"],
    ),
)

_GENERAL_COMMENT_DECL = types.FunctionDeclaration(
    name="post_general_comment",
    description="Post a review comment that applies to the MR as a whole.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "category": types.Schema(
                type=types.Type.STRING,
                description="Short label, e.g. 'MR Description', 'Testing'.",
            ),
            "body": types.Schema(
                type=types.Type.STRING,
                description="Full comment with explanation and suggestion.",
            ),
        },
        required=["category", "body"],
    ),
)

_REVIEW_TOOLS = [
    types.Tool(function_declarations=[_INLINE_COMMENT_DECL, _GENERAL_COMMENT_DECL])
]


# ── provider ─────────────────────────────────────────────────────────────────


class GeminiProvider(LLMProvider):
    """Gemini-backed reviewer using ``google-genai`` function calling."""

    def __init__(self, model: str = "gemini-2.0-flash", api_key: str | None = None):
        key = api_key or env("GEMINI_API_KEY")
        self._client = genai.Client(api_key=key)
        self._model = model

    # -- LLMProvider interface ------------------------------------------------

    def analyse(self, system_instruction: str, user_prompt: str) -> list[Suggestion]:
        response = self._client.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=_REVIEW_TOOLS,
            ),
        )
        return self._parse(response)

    # -- internals ------------------------------------------------------------

    @staticmethod
    def _parse(response) -> list[Suggestion]:
        suggestions: list[Suggestion] = []
        for candidate in response.candidates:
            for part in candidate.content.parts:
                fc = part.function_call
                if fc is None:
                    continue
                args = dict(fc.args) if fc.args else {}
                if fc.name == "post_general_comment":
                    suggestions.append(
                        Suggestion(
                            kind=SuggestionKind.GENERAL,
                            category=args.get("category", "General"),
                            body=args.get("body", ""),
                        )
                    )
                elif fc.name == "post_inline_comment":
                    suggestions.append(
                        Suggestion(
                            kind=SuggestionKind.INLINE,
                            category=args.get("category", "Code Review"),
                            body=args.get("body", ""),
                            old_path=args.get("old_path", ""),
                            new_path=args.get("new_path", ""),
                            new_line=int(args.get("new_line", 0)),
                        )
                    )
        return suggestions

