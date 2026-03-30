from typing import Any

import httpx

from app.exceptions import AppError


class GitHubClient:
    def __init__(self, token: str, base_url: str) -> None:
        self.client = httpx.AsyncClient(
            base_url=base_url,
            timeout=20.0,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "github-cloud-connector",
            },
        )

    async def close(self) -> None:
        await self.client.aclose()

    async def list_repositories(self, owner: str) -> list[dict[str, Any]]:
        try:
            data = await self._request_json("GET", f"/users/{owner}/repos")
        except AppError as exc:
            if exc.status_code != 404:
                raise
            data = await self._request_json("GET", f"/orgs/{owner}/repos")

        repos = []
        for repo in data:
            repos.append(
                {
                    "id": repo["id"],
                    "name": repo["name"],
                    "full_name": repo["full_name"],
                    "private": repo["private"],
                    "html_url": repo["html_url"],
                    "description": repo.get("description"),
                }
            )
        return repos

    async def list_issues(self, owner: str, repo: str) -> list[dict[str, Any]]:
        data = await self._request_json(
            "GET",
            f"/repos/{owner}/{repo}/issues",
            params={"state": "open", "per_page": 30},
        )

        issues = []
        for issue in data:
            if "pull_request" in issue:
                continue
            issues.append(
                {
                    "id": issue["id"],
                    "number": issue["number"],
                    "title": issue["title"],
                    "state": issue["state"],
                    "html_url": issue["html_url"],
                    "body": issue.get("body"),
                }
            )
        return issues

    async def create_issue(self, owner: str, repo: str, title: str, body: str | None) -> dict[str, Any]:
        issue = await self._request_json(
            "POST",
            f"/repos/{owner}/{repo}/issues",
            json={"title": title, "body": body},
        )
        return {
            "id": issue["id"],
            "number": issue["number"],
            "title": issue["title"],
            "state": issue["state"],
            "html_url": issue["html_url"],
            "body": issue.get("body"),
        }

    async def _request_json(self, method: str, url: str, **kwargs: Any) -> Any:
        response = await self.client.request(method, url, **kwargs)
        self._raise_for_github_error(response)
        return response.json()

    def _raise_for_github_error(self, response: httpx.Response) -> None:
        if response.is_success:
            return

        if response.status_code == 401:
            raise AppError("GitHub authentication failed. Check your token.", 401)

        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            raise AppError("GitHub rate limit exceeded.", 429)

        if response.status_code == 404:
            raise AppError("GitHub resource not found.", 404)

        if response.status_code == 422:
            message = self._extract_message(response) or "GitHub rejected the request."
            raise AppError(message, 400)

        if response.status_code == 403:
            message = self._extract_message(response) or "GitHub refused the request."
            raise AppError(message, 403)

        response.raise_for_status()

    def _extract_message(self, response: httpx.Response) -> str | None:
        try:
            payload = response.json()
        except ValueError:
            return None

        message = payload.get("message")
        errors = payload.get("errors")
        if isinstance(errors, list) and errors:
            first_error = errors[0]
            if isinstance(first_error, dict) and first_error.get("message"):
                return f"{message}: {first_error['message']}"
        return message
