# Family Tree Backend

A RESTful API for managing family trees — members, relationships, and tree visualization — built with FastAPI and async PostgreSQL.

## Tech Stack

- **FastAPI** — async web framework with auto-generated OpenAPI docs
- **SQLAlchemy 2** (async) + **asyncpg** — async ORM and PostgreSQL driver
- **Alembic** — database migrations
- **Pydantic v2** — data validation and settings management
- **python-jose** + **passlib** — JWT authentication and password hashing
- **Docker Compose** — PostgreSQL containerization
- **pytest** + **httpx** — async testing

## Project Structure

```
backend/
├── main.py                  # FastAPI app, CORS, exception handler, routers
├── core/
│   ├── config.py            # Settings (env-based via pydantic-settings)
│   ├── deps.py              # Auth dependencies & RBAC (admin/editor/member)
│   ├── security.py          # JWT token creation, password hashing
│   └── exceptions.py        # Custom AppException
├── db/
│   ├── base.py              # SQLAlchemy declarative base
│   ├── session.py           # Async engine & session factory
│   └── models/
│       ├── user.py          # User model (phone-based auth)
│       ├── member.py        # Family member model
│       └── relationship.py  # Relationship model (marriage, child, adopted)
├── schemas/                 # Pydantic request/response schemas
├── crud/                    # Database CRUD operations
├── services/                # Business logic layer
├── routers/                 # API route definitions
├── migrations/              # Alembic migration versions
├── tests/                   # Async test suite
├── docker-compose.yml       # PostgreSQL 15 service
├── requirements.txt         # Python dependencies
└── .env.example             # Environment variable template
```

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (for PostgreSQL)

### 1. Clone and install dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` with your values:

| Variable | Description | Default |
|----------|-------------|---------|
| `PROJECT_NAME` | App name | `Family Tree` |
| `VERSION` | App version | `1.0.0` |
| `API_V1_STR` | API prefix | `/api` |
| `POSTGRES_USER` | DB username | `postgres` |
| `POSTGRES_PASSWORD` | DB password | `postgres` |
| `POSTGRES_SERVER` | DB host | `localhost` |
| `POSTGRES_PORT` | DB port | `5433` |
| `POSTGRES_DB` | DB name | `family_tree` |
| `SECRET_KEY` | JWT secret | — |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token TTL (minutes) | `10080` (7 days) |
| `CORS_ORIGINS` | Allowed origins (comma-separated) | `http://localhost:3000` |

### 3. Start the database

```bash
docker compose up -d
```

This starts PostgreSQL 15 on **port 5433**.

### 4. Run migrations

```bash
alembic upgrade head
```

### 5. Start the server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is now available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

## API Endpoints

Base path: `/api`

### Authentication

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/auth/register` | Register first user (becomes admin) | Public |
| POST | `/api/auth/login` | Login with phone + password | Public |
| POST | `/api/auth/change-password` | Change current password | Authenticated |

### Users

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/users/me` | Get current user profile | Authenticated |
| GET | `/api/users` | List all users | Admin |
| POST | `/api/users` | Create a user | Admin |
| PATCH | `/api/users/{id}` | Update a user | Admin |
| PATCH | `/api/users/{id}/status` | Activate / deactivate user | Admin |

### Members

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/members` | Create a family member | Editor+ |
| GET | `/api/members` | List members | Member+ |
| GET | `/api/members/{id}` | Get member detail | Member+ |
| PATCH | `/api/members/{id}` | Update a member | Editor+ |
| DELETE | `/api/members/{id}` | Delete a member | Editor+ |

### Relationships

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/relationships` | Create a relationship | Editor+ |
| GET | `/api/relationships` | List relationships | Member+ |
| GET | `/api/relationships/{id}` | Get relationship detail | Member+ |
| PATCH | `/api/relationships/{id}` | Update a relationship | Editor+ |
| DELETE | `/api/relationships/{id}` | Delete a relationship | Editor+ |

Supported relationship types: `marriage`, `biological_child`, `adopted_child`

### Tree

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/tree/{root_id}` | Get descendants tree | Member+ |
| GET | `/api/tree/{root_id}/ancestors` | Get ancestors (max_depth: 1–10) | Member+ |
| GET | `/api/tree/{root_id}/network` | Get family network (BFS) | Member+ |

### Data

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/data/export` | Export all data as JSON | Admin |
| POST | `/api/data/import` | Import data from JSON | Admin |

### Stats & Events

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/stats` | Family statistics | Member+ |
| GET | `/api/events` | Upcoming birthdays & anniversaries | Member+ |

### Health Check

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Returns `{"status": "ok", "version": "..."}` |

## Authentication

The API uses **JWT Bearer tokens** with **phone number** as the login identifier.

**Roles** (RBAC):
- **admin** — full access, user management
- **editor** — create/update/delete members and relationships
- **member** — read-only access to family data

The first registered user is automatically assigned the **admin** role. Subsequent users are created by an admin.

When a member is created with a phone number matching an existing user, they are automatically linked. The reverse also applies — creating a user with a phone matching a member auto-links them.

## Database

**Models:**
- `users` — app users with phone-based auth and role
- `members` — family members with biographical data
- `relationships` — connections between members (marriage, parent-child)

Tree queries use **recursive CTEs** for descendants/ancestors and **BFS** for network traversal.

### Running migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply all migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

## Testing

Tests run against an **in-memory SQLite** database.

```bash
pytest
```

```bash
# With verbose output
pytest -v

# Run a specific test file
pytest tests/test_auth.py
```

## License

This project is private.
