# CI Test Results Service

![tests](https://github.com/alatsharwari0115/ci-test-results-service/actions/workflows/tests.yml/badge.svg)

A backend service that collects CI test results, stores them, and flags flaky tests.

## What It Does
- Accepts test results from CI pipelines through a REST API, with request validation
- Validates input: test_name must be non-empty and duration_ms must be zero or more.
- Stores results in SQLite, so data survives restarts
- Detects flaky tests: a test is flaky when it both passed and failed on the **same commit**
- Reports a per-test **flakiness rate** across commits

## API
| Method | Path | Description |
|---|---|---|
| GET | `/` | Service message |
| GET | `/health` | Health check |
| POST | `/results` | Store a result. Returns `201` and the new `id`, or `422` for invalid input |
| GET | `/results` | List all stored results |
| GET | `/flaky` | List tests with mixed results on the same commit |
| GET | `/flaky/rates` | Flakiness rate per test |

Example body for `POST /results`:
```json
{
  "test_name": "test_login",
  "status": "passed",
  "commit_sha": "abc123",
  "duration_ms": 120
}
```
`status` must be `passed` or `failed`.

Example response from `GET /flaky/rates`:
```json
[{"test_name": "test_login", "commits": 2, "flaky_commits": 1, "flakiness_rate": 0.5}]
```

## How Flakiness Is Defined
Results are grouped by test name and commit. If a group contains both `passed` and `failed`, the test is flagged for that commit. **Flakiness rate** is the number of commits where a test had mixed results divided by the number of commits where it ran. A test that always fails is **broken, not flaky**, and a test that fails on one commit and passes on the next is a **regression**, so neither is flagged.

## Tech Stack
- **Language:** Python
- **Framework:** FastAPI (validation with Pydantic)
- **Database:** SQLite
- **Testing:** pytest, with a temporary database per test
- **Packaging and CI:** Docker, GitHub Actions

## Run Locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Interactive API docs are at `http://127.0.0.1:8000/docs`.

## Run With Docker
```bash
docker build -t ci-test-results-service .
docker run -p 8000:8000 ci-test-results-service
```
**Note:** the SQLite file lives inside the container, so data is lost when the container is removed. Restarting the same container keeps it.

## Run Tests
```bash
pytest -v
```
Tests use a temporary database, so they never touch real data. Tests also run on every push through GitHub Actions.

## Limitations and Roadmap
- SQLite allows one writer at a time and lives on one machine, so it suits a small service, not high write volume.
- **Planned:** PostgreSQL as a separate service, and a mounted volume or managed database for persistence.
- **Planned:** idempotent writes, so a retried result isn't stored twice.