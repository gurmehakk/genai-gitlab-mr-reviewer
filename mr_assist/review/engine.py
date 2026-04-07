"""Review engine – orchestrates LLM calls across prompt profiles."""

from __future__ import annotations

from typing import TYPE_CHECKING

import click

from mr_assist.config import get_prompts
from mr_assist.review import MergeRequestContext, Suggestion

if TYPE_CHECKING:
    from mr_assist.providers import LLMProvider


def run_review(
    provider: LLMProvider,
    mr_ctx: MergeRequestContext,
    profiles: list[str] | None = None,
    style_guide: str = "",
    max_context_chars: int = 2_000_000,
) -> list[Suggestion]:
    """Run one or more review profiles and return merged suggestions."""

    prompt_text = mr_ctx.to_prompt_text(style_guide=style_guide)

    if len(prompt_text) > max_context_chars:
        click.echo(click.style("⚠  Context too long – skipping AI review.", fg="red"))
        return []

    prompts_cfg = get_prompts()
    available = prompts_cfg.get("review_profiles", {})

    active_profiles: list[str] = profiles if profiles else list(available.keys())

    all_suggestions: list[Suggestion] = []

    for name in active_profiles:
        system_instruction = available.get(name)
        if system_instruction is None:
            click.echo(click.style(f"  ⚠ unknown profile '{name}' – skipped", fg="yellow"))
            continue

        # Replace the *preamble anchor with the actual preamble text
        preamble = prompts_cfg.get("preamble", "")
        system_instruction = system_instruction.replace("*preamble", preamble)

        click.echo(f"  🔍 {click.style(name, fg='green')} …", nl=False)
        suggestions = provider.analyse(system_instruction, prompt_text)
        click.echo(f" {len(suggestions)} suggestion(s)")
        all_suggestions.extend(suggestions)

    return all_suggestions

