from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.exceptions import AppError
from app.github_client import GitHubClient
from app.models import CreateIssueRequest, ErrorResponse, IssueResponse, RepositoryResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.github = None
    if settings.github_token:
        app.state.github = GitHubClient(settings.github_token, settings.github_api_base_url)
    try:
        yield
    finally:
        if app.state.github is not None:
            await app.state.github.close()


app = FastAPI(
    title="GitHub Connector",
    description="Small FastAPI service that talks to the GitHub API.",
    version="1.0.0",
    lifespan=lifespan,
)


def github(request: Request) -> GitHubClient:
    client = request.app.state.github
    if client is None:
        raise AppError("GITHUB_TOKEN is missing. Add it to your .env file and restart the server.", 500)
    return client


def error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": message})


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return error_response(exc.status_code, exc.message)


@app.exception_handler(httpx.HTTPError)
async def httpx_exception_handler(_: Request, exc: httpx.HTTPError):
    return error_response(status.HTTP_502_BAD_GATEWAY, f"GitHub API request failed: {exc}")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/repos/{owner}",
    response_model=list[RepositoryResponse],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 429: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def list_repositories(owner: str, request: Request) -> list[RepositoryResponse]:
    return await github(request).list_repositories(owner)


@app.get(
    "/issues/{owner}/{repo}",
    response_model=list[IssueResponse],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 429: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def list_repository_issues(owner: str, repo: str, request: Request) -> list[IssueResponse]:
    return await github(request).list_issues(owner, repo)


@app.post(
    "/issues",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 429: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def create_issue(payload: CreateIssueRequest, request: Request) -> IssueResponse:
    return await github(request).create_issue(
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        body=payload.body,
    )
