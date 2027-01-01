# Forge API

A REST API in **FastAPI**, designed as an intermediate-level portfolio piece for Python backend roles. It demonstrates JWT authentication, CRUD with ownership, strict validation with Pydantic v2, OpenAPI documentation and rate limiting.

> **Live demo (GitHub Pages):** [https://anidroid1184.github.io/forge-api/](https://anidroid1184.github.io/forge-api/)

---

## Why this project exists

Recruiters and technical teams usually look for concrete evidence that a candidate can:

- Design clear, versioned REST APIs
- Implement stateless authentication (JWT) with secure password hashing
- Apply authorization per resource (each user only sees their own)
- Validate input and reject malicious payloads
- Document architecture and operations decisions
- Write tests that try to **break** the system, not just cover the happy path

Forge API condenses those skills into a small but complete repository.

---

## Tech stack

| Layer | Technology |
|------|------------|
| Framework | FastAPI ~0.115 |
| Server | Uvicorn |
| Validation | Pydantic v2 |
| Auth | python-jose (JWT) + passlib/bcrypt |
| Persistence | SQLAlchemy 2 + SQLite |
| Rate limiting | slowapi (in-memory token bucket) |
| Tests | pytest + httpx (TestClient) |
| Quality | ruff, mypy, detect-secrets, pip-audit |

---

## Main features

### JWT authentication
- Sign-up with password validation (length, upper/lower case, not only numeric)
- Login that returns a Bearer `access_token`
- Endpoints protected with the `get_current_user` dependency

### Notes CRUD with ownership
- Each note belongs to a user (`owner_id`)
- A user can **never** read, edit or delete someone else's notes (404, not 403, to avoid revealing that they exist)

### Pydantic v2 validation
- Length limits on title and content
- Extra fields are rejected (`extra="forbid"`)
- Structured error messages (422)

### Rate limiting
- Configurable global limit (`RATE_LIMIT_DEFAULT`)
- Stricter limit on `/auth/*` (`RATE_LIMIT_AUTH`)
- HTTP 429 response with details

### Basic observability
- `GET /health` — status, version and timestamp
- Interactive OpenAPI at `/docs`

---

## Quick start (5 minutes)

### Requirements
- Python 3.11+
- [uv](https://github.com/astral-sh/uv) or pip

### 1. Clone and install

```bash
git clone https://github.com/anidroid1184/forge-api.git
cd forge-api
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Set up the environment

```bash
cp .env.example .env
# Edit SECRET_KEY: openssl rand -hex 32
```

### 3. Run the API

```bash
forge-api
# or: uvicorn forge_api.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. Documentation: `http://127.0.0.1:8000/docs`.

### 4. Manual test flow

```bash
# Sign up
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","password":"SecurePass1"}'

# Login
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","password":"SecurePass1"}' | jq -r .access_token)

# Create a note
curl -s -X POST http://127.0.0.1:8000/api/v1/notes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"First forge","content":"Test content"}'
```

---

## Project structure

```
forge-api/
├── src/forge_api/          # Source code
│   ├── api/                # Routes and dependencies
│   ├── core/               # Security and rate limit
│   ├── models/             # SQLAlchemy models
│   ├── schemas/            # Pydantic schemas
│   ├── services/           # Business logic
│   ├── config.py
│   ├── database.py
│   └── main.py
├── tests/                  # Adversarial tests with pytest
├── docs/                   # Architecture, security, runbook
├── site/                   # Static landing page (GitHub Pages)
└── .github/workflows/      # Pages CI
```

---

## Tests

The tests are designed to **attack** the API, not just to check for 200 responses:

| Area | Scenarios |
|------|------------|
| Auth | Invalid JWT, expired, altered signature, missing subject, nonexistent user |
| Ownership | User B attempts CRUD on user A's resources |
| Validation | Oversized payloads, extra fields, empty title, invalid emails |
| Rate limit | Burst on `/auth/register` until it gets a 429 |
| Security | SQL injection strings in login (no bypass) |

```bash
pytest -v
```

---

## Docker (optional)

```bash
cp .env.example .env
docker compose up --build
```

Healthcheck included. SQLite data persists in the `forge_data` volume.

---

## Pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

Hooks: **ruff** (lint + format), **mypy**, **detect-secrets**, **pip-audit**.

---

## Additional documentation

- [docs/architecture.md](docs/architecture.md) — layers, flows and design decisions
- [docs/security.md](docs/security.md) — threat model and controls
- [docs/runbook.md](docs/runbook.md) — operations, incidents and deployment

---

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | No | Health check |
| POST | `/api/v1/auth/register` | No | Sign up |
| POST | `/api/v1/auth/login` | No | Login → JWT |
| GET | `/api/v1/notes` | Yes | List my notes |
| POST | `/api/v1/notes` | Yes | Create a note |
| GET | `/api/v1/notes/{id}` | Yes | Get own note |
| PATCH | `/api/v1/notes/{id}` | Yes | Update own note |
| DELETE | `/api/v1/notes/{id}` | Yes | Delete own note |

---

## Environment variables

See [.env.example](.env.example). **Never** commit `.env` with real secrets.

---

## License

MIT — see [LICENSE](LICENSE).

---

## Author

Python backend portfolio project. Repository: [github.com/anidroid1184/forge-api](https://github.com/anidroid1184/forge-api).
