from pydantic import BaseModel, Field


class RepositoryResponse(BaseModel):
    id: int
    name: str
    full_name: str
    private: bool
    html_url: str
    description: str | None = None


class IssueResponse(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    body: str | None = None


class CreateIssueRequest(BaseModel):
    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    body: str | None = None


class ErrorResponse(BaseModel):
    detail: str
