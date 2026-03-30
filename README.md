# GitHub Cloud Connector

This is a small FastAPI backend that connects to GitHub using a Personal Access Token and exposes a few useful REST endpoints.

## Features

- GitHub authentication using `GITHUB_TOKEN`
- List repositories for a user or org
- List issues for a repository
- Create an issue in a repository
- Clear error responses for bad tokens, missing repos, validation errors, and GitHub API failures

## Tech Stack

- Python
- FastAPI
- HTTPX

## Project Structure

```text
app/
  __init__.py
  config.py
  exceptions.py
  github_client.py
  main.py
  models.py
requirements.txt
README.md
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root:

```env
GITHUB_TOKEN=your_github_personal_access_token
```

Use a token with `repo` access if you want to create issues in private repositories.
If the token is missing, the server will still start, but GitHub endpoints will return a clear error until you add it.

## Run

Start the API server:

```bash
uvicorn main:app --reload
```

Run this command from the project root folder. Do not `cd app` before starting the server.

Server URL:

```text
http://127.0.0.1:8000
```

Swagger docs:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

### 1. Health Check

`GET /health`

Response:

```json
{
  "status": "ok"
}
```

### 2. List Repositories

`GET /repos/{owner}`

Example:

```bash
curl http://127.0.0.1:8000/repos/octocat
```

### 3. List Issues

`GET /issues/{owner}/{repo}`

Example:

```bash
curl http://127.0.0.1:8000/issues/octocat/Hello-World
```

### 4. Create Issue

`POST /issues`

Example:

```bash
curl -X POST http://127.0.0.1:8000/issues \
  -H "Content-Type: application/json" \
  -d "{\"owner\":\"your-org\",\"repo\":\"your-repo\",\"title\":\"Bug report\",\"body\":\"Issue created from the connector\"}"
```

Sample request body:

```json
{
  "owner": "your-org",
  "repo": "your-repo",
  "title": "Bug report",
  "body": "Issue created from the connector"
}
```

## Error Handling

The API maps common GitHub failures to usable HTTP responses:

- `400` for invalid request payloads rejected by GitHub
- `401` for invalid authentication
- `403` for requests GitHub refuses
- `404` for unknown repository/user resources
- `429` for GitHub rate limit exhaustion
- `502` for upstream GitHub API/network failures

## Notes

- The GitHub token is never hardcoded in the source code.
- The connector uses live GitHub API calls.
- The code is intentionally kept simple and easy to follow.
