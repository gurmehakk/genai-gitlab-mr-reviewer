"""Terminal-based interactive approval loop for review suggestions."""

from __future__ import annotations

import click

from mr_assist.review import Suggestion


def present_suggestion(idx: int, total: int, s: Suggestion) -> None:
    """Pretty-print one suggestion."""
    click.echo(f"\n{'─' * 64}")
    click.echo(click.style(f"  [{idx}/{total}]  {s.category}", fg="cyan", bold=True))
    click.echo(f"{'─' * 64}")
    if s.kind.value == "inline":
        click.echo(f"  📄  {s.new_path}:{s.new_line}")
    click.echo(f"\n{s.body}\n")
    click.echo(f"{'─' * 64}")


def approve_suggestions(suggestions: list[Suggestion]) -> list[Suggestion]:
    """Walk the user through each suggestion.  Returns the accepted ones."""
    accepted: list[Suggestion] = []
    auto = False

    for idx, s in enumerate(suggestions, 1):
        present_suggestion(idx, len(suggestions), s)

        if auto:
            accepted.append(s)
            click.echo(click.style("  ✓ auto-approved", fg="green"))
            continue

        choice = click.prompt(
            "  [y] post  [n] skip  [e] edit  [a] approve rest",
            type=click.Choice(["y", "n", "e", "a"], case_sensitive=False),
            default="y",
            show_choices=False,
        )

        if choice == "n":
            click.echo(click.style("  ✗ skipped", fg="yellow"))
            continue

        if choice == "e":
            edited = click.edit(s.body)
            if edited is not None:
                s.body = edited.strip()
                click.echo(click.style("  ✎ edited", fg="blue"))

        if choice == "a":
            auto = True

        accepted.append(s)
        click.echo(click.style("  ✓ accepted", fg="green"))

    return accepted

