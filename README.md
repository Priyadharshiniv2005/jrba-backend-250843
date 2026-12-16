# Kalvi Reading Room - Library Management REST API

## Project Overview
Kalvi Reading Room is a small Flask + SQLite REST API for managing a community library's books, loans, and member loan summaries. It includes book CRUD endpoints, loan creation/return endpoints with business rules, and a member summary endpoint.

## Features
- Health check endpoint
- List books with calculated available copies
- Filter books by category and search by title (case-insensitive)
- Get a single book by ID
- Create, update, and delete books (API key protected)
- Borrow a book (API key protected) with due-date/availability/limit rules
- Return a book (API key protected) with fine calculation
- View member loan summary (active/overdue/total fine)

## Technology Stack
- Python 3
- Flask
- SQLite (sqlite3 standard library)
- pytest (tests)

## Project Structure
```text
jrba-backend-250843/
  app.py              # Flask app and API endpoints
  loans.py            # Loan business-rule functions
  schema.sql          # SQLite schema
  seed.sql            # Seed data
  library.db          # Local SQLite database (not modified by this work)
  queries.sql         # SQL query notes
  test_loans.py       # Unit tests for loans.py
  tests/
    test_api.py       # API tests (Flask test client)
  BUGS.md             # Bug report for loans.py
  README.md           # Project documentation
  requirements.txt    # Python dependencies
```

## Installation Instructions (Windows)
```powershell
# From the project folder
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Database ER Diagram
- See [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md) for the Mermaid ER diagram (entities, PK/FK/UK, relationships).

## Database Setup
- The app uses library.db by default (LIBRARY_DB env var can override the path).
- On startup, pp.py initializes the database only if the configured DB file does not exist (it runs schema.sql then seed.sql).
- The existing library.db in this repository was not modified/reset for this task.
- Automated API tests use a separate temporary database with fresh seed data per test.

## How to Run the Flask Server
```powershell
# Optional: set API key (defaults to kalvi-dev-key if not set)
$env:LIBRARY_API_KEY = "kalvi-dev-key"

# Optional: use a custom DB path
# $env:LIBRARY_DB = "library.db"

.\.venv\Scripts\python.exe app.py
```
Server runs on http://127.0.0.1:5000.

## API Endpoints (9) and Status Codes

| Method | Endpoint | Auth | Description | Status Codes |
|---|---|---:|---|---|
| GET | /health | No | Health check | 200 |
| GET | /books | No | List books (supports category, search) | 200 |
| GET | /books/<id> | No | Get one book with availability | 200, 404 |
| POST | /books | Yes | Create a book | 201, 400, 401 |
| PUT | /books/<id> | Yes | Replace/update a book | 200, 400, 401, 404 |
| DELETE | /books/<id> | Yes | Delete a book (blocked if it has loans) | 204, 401, 404, 409 |
| POST | /loans | Yes | Borrow a book (creates loan) | 201, 400, 401, 404, 409 |
| POST | /loans/<id>/return | Yes | Return a book and calculate fine | 200, 400, 401, 404, 409 |
| GET | /members/<id>/summary | No | Member loan summary (	oday optional) | 200, 400, 404 |

Common error responses: 400 validation/JSON errors, 401 missing/invalid API key, 404 not found, 405 method not allowed, 409 business-rule conflict, 500 internal server error.

## API Key Authentication
- Protected endpoints require header: X-API-Key: <key>
- The app reads the expected key from LIBRARY_API_KEY.
- Default key (if env var is not set): kalvi-dev-key.
- Protected: POST /books, PUT /books/<id>, DELETE /books/<id>, POST /loans, POST /loans/<id>/return.
- Not protected: GET /health, GET /books, GET /books/<id>, GET /members/<id>/summary.

## Example API Requests (PowerShell / curl)
```powershell
# Health
curl http://127.0.0.1:5000/health

# List books (with filters)
curl "http://127.0.0.1:5000/books?category=Tamil"
curl "http://127.0.0.1:5000/books?search=ponni"

# Get one book
curl http://127.0.0.1:5000/books/1

# Create a book (API key required)
curl -X POST http://127.0.0.1:5000/books ^
  -H "Content-Type: application/json" ^
  -H "X-API-Key: kalvi-dev-key" ^
  -d "{\"title\":\"New Book\",\"author\":\"Someone\",\"category\":\"Science\",\"copies\":2}"

# Borrow a book (API key required; borrowed_on optional, defaults to today)
curl -X POST http://127.0.0.1:5000/loans ^
  -H "Content-Type: application/json" ^
  -H "X-API-Key: kalvi-dev-key" ^
  -d "{\"book_id\":2,\"member_id\":3,\"borrowed_on\":\"2026-12-16\"}"

# Return a book (API key required; returned_on optional, defaults to today)
curl -X POST http://127.0.0.1:5000/loans/5/return ^
  -H "Content-Type: application/json" ^
  -H "X-API-Key: kalvi-dev-key" ^
  -d "{\"returned_on\":\"2026-11-24\"}"

# Member summary (no API key; today optional)
curl "http://127.0.0.1:5000/members/1/summary?today=2026-12-16"
```

## How to Run Pytest
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Actual Test Result
- Command: .\.venv\Scripts\python.exe -m pytest -v
- Result: **28 passed, 0 failed** (includes 2 added regression tests)

## AI Assistance Disclosure
AI assistance (opencode) was used to help inspect the codebase, implement the Task 4 loan endpoints in pp.py, draft API tests in 	ests/test_api.py, and draft/update project documentation (BUGS.md, README.md). AI-assisted code/comments were marked in source/test files where applicable. All changes and test results should be reviewed by the student before submission.
