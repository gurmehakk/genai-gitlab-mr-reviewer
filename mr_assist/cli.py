"""CLI entry-point for MR Assist.

Usage examples
--------------
    mr-assist --project-id 42 --mr-iid 7
    mr-assist --url "https://gitlab.com/team/repo/-/merge_requests/7"
    mr-assist --poll
    mr-assist --project-id 42 --mr-iid 7 --no-interactive --publish
"""

from __future__ import annotations

import click

from mr_assist import __version__
from mr_assist.context import load_style_guide
from mr_assist.platforms.gitlab import GitLabPlatform
from mr_assist.providers.gemini import GeminiProvider
from mr_assist.review.engine import run_review
from mr_assist.review.interactive import approve_suggestions


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="mr-assist")
@click.option("--project-id", type=int, default=None, help="GitLab project ID.")
@click.option("--mr-iid", type=int, default=None, help="Merge request IID.")
@click.option("--url", type=str, default=None, help="Full GitLab MR URL.")
@click.option("--poll", is_flag=True, help="Review every MR where you are a reviewer.")
@click.option("--no-interactive", is_flag=True, help="Post all drafts without prompting.")
@click.option("--publish", is_flag=True, help="Publish draft notes immediately.")
@click.option("--model", type=str, default="gemini-2.0-flash", show_default=True, help="Gemini model name.")
@click.option("--style-guide", type=click.Path(exists=True), default=None, help="Path to a style-guide file.")
@click.option("--profile", multiple=True, help="Limit to specific review profile(s).")
@click.option("--no-files", is_flag=True, help="Skip fetching full file contents (faster for large MRs).")
def main(
    project_id: int | None,
    mr_iid: int | None,
    url: str | None,
    poll: bool,
    no_interactive: bool,
    publish: bool,
    model: str,
    style_guide: str | None,
    profile: tuple[str, ...],
    no_files: bool,
):
    """🔍 MR Assist — AI-powered merge request review assistant."""

    platform = GitLabPlatform()
    provider = GeminiProvider(model=model)
    guide_text = load_style_guide(style_guide)
    interactive = not no_interactive

    # ── resolve targets ──────────────────────────────────────────────────
    if url:
        targets = [platform.resolve_url(url)]
    elif project_id is not None and mr_iid is not None:
        targets = [(project_id, mr_iid)]
    elif poll:
        targets = platform.fetch_open_reviews()
        if not targets:
            click.echo("No MRs awaiting your review.")
            return
        click.echo(f"Found {len(targets)} MR(s).")
    else:
        click.echo(click.style(
            "Provide --project-id + --mr-iid, --url, or --poll.  See --help.",
            fg="red",
        ))
        raise SystemExit(1)

    profiles = list(profile) if profile else None

    # ── process each MR ──────────────────────────────────────────────────
    for pid, iid in targets:
        click.echo(f"\n{'━' * 60}")
        click.echo(f"  📋  Project {pid}  ·  MR !{iid}")
        click.echo(f"{'━' * 60}")

        fetch_files = not no_files
        mr_ctx = platform.fetch_mr(pid, iid, fetch_files=fetch_files)

        ctx_len = len(mr_ctx.to_prompt_text(guide_text))
        click.echo(f"  Title : {mr_ctx.title}")
        click.echo(f"  Diffs : {len(mr_ctx.raw_api_payload.get('changes', []))} file(s)")
        click.echo(f"  Files : {len(mr_ctx.file_contents)} fetched")
        click.echo(f"  Ctx   : {ctx_len:,} chars")

        # Auto-fallback: if context is too large and we fetched files, retry without
        if ctx_len > 2_000_000 and mr_ctx.file_contents:
            click.echo(click.style(
                "  ⚠ Context too large with full files — retrying with diff only…",
                fg="yellow",
            ))
            mr_ctx = platform.fetch_mr(pid, iid, fetch_files=False)
            ctx_len = len(mr_ctx.to_prompt_text(guide_text))
            click.echo(f"  Ctx   : {ctx_len:,} chars (diff only)\n")
        else:
            click.echo()

        suggestions = run_review(
            provider=provider,
            mr_ctx=mr_ctx,
            profiles=profiles,
            style_guide=guide_text,
        )

        if not suggestions:
            click.echo(click.style("  ✅ No issues — MR looks good!", fg="green"))
            continue

        click.echo(f"\n  📝 {len(suggestions)} suggestion(s) total\n")

        # interactive gate
        accepted = (
            approve_suggestions(suggestions) if interactive else suggestions
        )

        if not accepted:
            click.echo("  Nothing to post.")
            continue

        # post accepted suggestions as draft notes
        for s in accepted:
            platform.post_draft_note(pid, iid, s, mr_ctx.raw_api_payload)

        click.echo(click.style(
            f"\n  ✓ {len(accepted)} draft note(s) created.", fg="green",
        ))

        if publish:
            platform.publish_drafts(pid, iid)
            click.echo(click.style(
                "  🚀 Drafts published — visible to the MR author.", fg="green", bold=True,
            ))
        else:
            click.echo(
                "  💡 Review drafts in GitLab then publish when ready "
                "(or re-run with --publish)."
            )

