"""GitLab platform adapter – talks to the GitLab v4 REST API."""

from __future__ import annotations

import re
import urllib.parse

import requests

from mr_assist.config import env
from mr_assist.platforms import GitPlatform
from mr_assist.review import MergeRequestContext, Suggestion, SuggestionKind


class GitLabPlatform(GitPlatform):
    """Concrete adapter for GitLab using a Personal Access Token."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        username: str | None = None,
    ):
        self._base = (base_url or env("GITLAB_BASE_URL")).rstrip("/")
        self._token = token or env("GITLAB_TOKEN")
        self._user = username or env("GITLAB_USERNAME")

    # -- helpers --------------------------------------------------------------

    @property
    def _headers(self) -> dict[str, str]:
        return {"PRIVATE-TOKEN": self._token}

    def _api(self, method: str, path: str, **kw) -> requests.Response:
        url = f"{self._base}{path}"
        resp = requests.request(method, url, headers=self._headers, **kw)
        resp.raise_for_status()
        return resp

    # -- GitPlatform interface ------------------------------------------------

    def fetch_open_reviews(self) -> list[tuple[int, int]]:
        resp = self._api(
            "GET",
            f"/merge_requests?scope=all&reviewer_username={self._user}&state=opened",
        )
        return [(mr["project_id"], mr["iid"]) for mr in resp.json()]

    def fetch_mr(self, project_id: int, mr_iid: int, fetch_files: bool = True) -> MergeRequestContext:
        data = self._api(
            "GET",
            f"/projects/{project_id}/merge_requests/{mr_iid}/changes",
        ).json()

        diff_text = self._build_annotated_diff(data.get("changes", []))

        file_contents: dict[str, str] = {}
        if fetch_files:
            ref = data.get("sha") or data.get("diff_refs", {}).get("head_sha", "")
            for change in data.get("changes", []):
                content = self._fetch_file(project_id, change["new_path"], ref)
                if content is not None:
                    file_contents[change["new_path"]] = content

        return MergeRequestContext(
            project_id=project_id,
            mr_iid=mr_iid,
            title=data.get("title", ""),
            description=data.get("description", "") or "",
            diff_text=diff_text,
            file_contents=file_contents,
            raw_api_payload=data,
        )

    def post_draft_note(
        self, project_id: int, mr_iid: int, suggestion: Suggestion, raw_mr: dict
    ) -> None:
        body = suggestion.format_comment()
        if suggestion.kind == SuggestionKind.GENERAL:
            self._api(
                "POST",
                f"/projects/{project_id}/merge_requests/{mr_iid}/draft_notes",
                data={"note": body},
            )
        else:
            refs = raw_mr.get("diff_refs", {})
            self._api(
                "POST",
                f"/projects/{project_id}/merge_requests/{mr_iid}/draft_notes",
                json={
                    "note": body,
                    "position": {
                        "position_type": "text",
                        "base_sha": refs.get("base_sha", ""),
                        "start_sha": refs.get("start_sha", ""),
                        "head_sha": refs.get("head_sha", ""),
                        "old_path": suggestion.old_path,
                        "new_path": suggestion.new_path,
                        "new_line": suggestion.new_line,
                    },
                },
            )

    def publish_drafts(self, project_id: int, mr_iid: int) -> None:
        self._api(
            "POST",
            f"/projects/{project_id}/merge_requests/{mr_iid}/draft_notes/bulk_publish",
        )

    def resolve_url(self, url: str) -> tuple[int, int]:
        # Use urllib to strip the scheme + host, then parse the path only
        from urllib.parse import urlparse

        parsed = urlparse(url)
        # parsed.path looks like: /lending/d2c/credscore/-/merge_requests/1177
        path_match = re.search(r"^/(.+?)/-/merge_requests/(\d+)", parsed.path)
        if not path_match:
            raise ValueError(
                f"Cannot parse MR URL: {url}\n"
                "Expected: https://<host>/<namespace>/<project>/-/merge_requests/<iid>"
            )
        project_path = path_match.group(1)
        mr_iid = int(path_match.group(2))
        encoded = urllib.parse.quote(project_path, safe="")
        resp = self._api("GET", f"/projects/{encoded}")
        return resp.json()["id"], mr_iid

    # -- private helpers ------------------------------------------------------

    def _fetch_file(self, project_id: int, file_path: str, ref: str) -> str | None:
        encoded = urllib.parse.quote(file_path, safe="")
        try:
            resp = self._api(
                "GET",
                f"/projects/{project_id}/repository/files/{encoded}/raw?ref={ref}",
            )
            return resp.text
        except requests.HTTPError:
            return None

    @staticmethod
    def _build_annotated_diff(changes: list[dict]) -> str:
        """Turn the GitLab changes payload into annotated diff text."""
        parts: list[str] = []
        for idx, change in enumerate(changes):
            raw_diff: str = change.get("diff", "")
            if not raw_diff.strip().startswith("@@"):
                continue

            parts.append(f"DIFF [{idx}]")
            parts.append(f"OLD PATH: {change['old_path']}")
            parts.append(f"NEW PATH: {change['new_path']}")

            lines = raw_diff.split("\n")
            old_n = new_n = 0

            for i, line in enumerate(lines):
                stripped = line.strip()
                if i == 0:
                    # parse @@ -a,b +c,d @@ header
                    try:
                        inner = stripped.split("@@")[1]
                        old_n = int(inner.split("-")[1].split(",")[0])
                        new_n = int(inner.split("+")[1].split(",")[0])
                    except (IndexError, ValueError):
                        old_n = new_n = 1
                    parts.append(f"Header: {stripped}")
                elif stripped.startswith("-"):
                    parts.append(f"Line (OLD:{old_n}): {stripped}")
                    old_n += 1
                elif stripped.startswith("+"):
                    parts.append(f"Line (NEW:{new_n}): {stripped}")
                    new_n += 1
                else:
                    parts.append(f"Line (OLD:{old_n}, NEW:{new_n}): {stripped}")
                    old_n += 1
                    new_n += 1

            parts.append("")  # blank line between diffs

        return "\n".join(parts)

