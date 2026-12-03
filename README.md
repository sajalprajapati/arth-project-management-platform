# ARTH Project Management Platform

A lightweight, Jira/Trello-inspired project management platform built for the ARTH Full Stack Engineer assignment.

The application lets registered users create projects, invite other registered users as project members, create and track tasks, and monitor progress on a dashboard. Every protected operation passes through a single, centralized **Policy-Based Access Control (PBAC)** layer; Role-Based Access Control is deliberately not used anywhere in the codebase.

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, FastAPI |
| Client | React 18 (Vite), React Router, Axios |
| Database | PostgreSQL 16 |
| ORM / Migrations | SQLAlchemy 2.0 / Alembic |
| Authentication | JWT (PyJWT), bcrypt password hashing |
| Authorization | Custom PBAC engine driven by `policies.yaml` |
| Testing | Pytest + FastAPI TestClient |
| Containerization | Docker, Docker Compose |
| CI | GitHub Actions |

---

## Table of contents

1. [Features](#1-features)
2. [Quick start with Docker](#2-quick-start-with-docker)
3. [Local setup without Docker](#3-local-setup-without-docker)
4. [Environment variables](#4-environment-variables)
5. [Architecture overview](#5-architecture-overview)
6. [Database schema](#6-database-schema)
7. [PBAC implementation](#7-pbac-implementation)
8. [API documentation](#8-api-documentation)
9. [Testing](#9-testing)
10. [Assumptions](#10-assumptions)
11. [Trade-offs](#11-trade-offs)
12. [Repository structure](#12-repository-structure)

---

## 1. Features

**Authentication**
- User registration with email uniqueness and password strength validation
- Login issuing a short-lived JWT access token and a long-lived refresh token
- Refresh-token rotation, server-side revocation and logout
- `GET /api/auth/me` for session restoration, all other endpoints protected

**Projects**
- Create, read, update and delete projects
- Project listing restricted to projects the requester is a member of
- Member management: add a registered user by email or id, remove a member
- Member and task counts plus a completion ratio for every project card

**Tasks**
- Create, read, update (PUT and PATCH) and delete tasks
- Attributes: title, description, assignee, priority, status, due date, creator, timestamps
- Statuses `Todo`, `In Progress`, `Completed`; priorities `Low`, `Medium`, `High`
- Full-text search on title and description, status filter, priority filter, "assigned to me" filter, project filter and pagination, all combinable in one request

**Authorization**
- One entry point: `authorize(user, action, resource)`
- Policies declared in YAML and validated at startup, not hardcoded in controllers
- Denials return `403` with the exact unmet conditions; the task-completion policy returns `422` with a human-readable reason

**Dashboard**
- Total projects, active projects, total tasks, completed tasks and pending tasks
- Recent projects and recent tasks, always scoped to the requester's visible projects

**Client experience**
- Protected routes, session restore, automatic access-token refresh on `401`
- Kanban board with drag-and-drop **and** a status dropdown on every card
- Form validation, loading indicators, empty states, error states and toast feedback
- Responsive layout for desktop, tablet and mobile widths

---

## 2. Quick start with Docker

Docker is the supported way to run the whole stack.

```bash
git clone <your-repository-url>
cd arth-project-management-platform

cp .env.example .env

docker compose up --build
```

| Service | URL |
| --- | --- |
| Client application | http://localhost:3000 |
| API | http://localhost:8000/api |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Health check | http://localhost:8000/api/health |

The backend container applies `alembic upgrade head` before the API starts, so the schema is created on first boot. PostgreSQL data lives in the `postgres_data` named volume, so `docker compose down` followed by `docker compose up` keeps all existing data. Use `docker compose down -v` to start from an empty database.

The client container serves the production build through nginx and proxies `/api` to the backend container by service name, so no CORS configuration is needed in the Docker setup.

**First run walkthrough**

1. Open http://localhost:3000 and register two users (for example `owner@example.com` and `member@example.com`).
2. Sign in as the first user and create a project.
3. Open the project and add the second user by email in the **Members** panel.
4. Create a task, assign it, then move it between columns by dragging the card.
5. Sign in as the second user to confirm the project is now visible, and that owner-only actions are rejected.

---

## 3. Local setup without Docker

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # then set DATABASE_URL and SECRET_KEY

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Create the database first, for example:

```sql
CREATE DATABASE arth_pm;
CREATE USER arth_user WITH PASSWORD 'arth_password';
GRANT ALL PRIVILEGES ON DATABASE arth_pm TO arth_user;
```

SQLite also works for a quick local run: `DATABASE_URL=sqlite+pysqlite:///./arth_pm.db`.

### Client

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The dev server runs on http://localhost:5173 and proxies `/api` to `http://localhost:8000` (configurable through `VITE_DEV_API_PROXY`).

---

## 4. Environment variables

### Backend (`backend/.env`)

| Variable | Purpose | Example |
| --- | --- | --- |
| `ENVIRONMENT` | Environment name used in logs and the health response | `development` |
| `LOG_LEVEL` | Root log level | `INFO` |
| `DATABASE_URL` | SQLAlchemy connection URL | `postgresql+psycopg2://arth_user:arth_password@db:5432/arth_pm` |
| `SECRET_KEY` | JWT signing key — must be long and random in production | `a-long-random-string` |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime | `7` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:3000,http://localhost:5173` |
| `POLICY_FILE` | Path to the PBAC policy document | `app/authorization/policies.yaml` |

### Client (`frontend/.env`)

| Variable | Purpose | Example |
| --- | --- | --- |
| `VITE_API_BASE_URL` | API base path used by Axios | `/api` |
| `VITE_DEV_API_PROXY` | Backend target for the Vite dev proxy | `http://localhost:8000` |

### Compose (`.env` in the repository root)

Database credentials, published ports and the backend settings above. `.env.example` lists every key with safe placeholder values; the real `.env` is git-ignored and never committed.

---

## 5. Architecture overview

```
┌──────────────────────────────┐        ┌──────────────────────────────────────────┐
│  React client (Vite, nginx)  │        │            FastAPI backend               │
│                              │        │                                          │
│  pages / components          │        │  routers      HTTP layer, status codes   │
│  context  (auth, toasts)     │  HTTP  │     ↓                                    │
│  hooks    (async, debounce)  │ ─────► │  services     business logic, queries    │
│  services (axios + refresh)  │  JSON  │     ↓                                    │
└──────────────────────────────┘        │  authorization  authorize(user, …)       │
                                        │     ↓                                    │
                                        │  models       SQLAlchemy ORM             │
                                        │     ↓                                    │
                                        │  PostgreSQL (Alembic migrations)         │
                                        └──────────────────────────────────────────┘
```

### Backend layers

| Directory | Responsibility |
| --- | --- |
| `app/core` | Settings, logging, security primitives, exception types, exception handlers |
| `app/database` | Declarative base, timestamp mixin, engine and session management |
| `app/models` | ORM table definitions and enumerations |
| `app/schemas` | Pydantic request and response models, response envelope, pagination |
| `app/routers` | HTTP endpoints, status codes, query-parameter validation |
| `app/services` | Business logic and database access, calls into the authorization layer |
| `app/authorization` | Actions, resource descriptors, conditions, policy engine, policy document, visibility scopes |
| `app/tests` | Pytest suites covering auth, projects, tasks, PBAC, dashboard and an end-to-end flow |
| `alembic` | Migration environment and versioned migrations |

A router never reads the database and never decides authorization; it validates input, delegates to a service and shapes the response. A service loads the resource, asks the authorization layer for a decision, then performs the work. The authorization layer has no database dependency at all: it receives plain attribute dictionaries, which keeps it unit-testable in isolation.

### Response envelope

Every successful response shares one shape:

```json
{ "success": true, "message": "Tasks retrieved successfully.", "data": { } }
```

Every error, including validation failures and unhandled exceptions, shares another:

```json
{ "success": false, "error": { "code": "authorization_denied", "message": "Only the project owner can perform this action.", "details": { } } }
```

Paginated payloads always carry `items`, `page`, `limit`, `total` and `total_pages`.

### Authentication workflow

1. `POST /api/auth/register` validates the payload, rejects duplicate emails and stores a bcrypt hash (cost factor 12). Plaintext passwords are never stored or logged.
2. `POST /api/auth/login` verifies the password, returns a signed access token (`sub`, `type`, `jti`, `iat`, `exp`) and a refresh token, and records the refresh token's `jti` in the `refresh_tokens` table.
3. A reusable `get_current_user` dependency validates the `Authorization: Bearer` header on every protected endpoint, checks the signature, expiry and token type, then loads the user.
4. `POST /api/auth/refresh` rotates the refresh token: the presented token is revoked and a new pair is issued, so a replayed refresh token is rejected.
5. `POST /api/auth/logout` revokes the presented refresh token, or every active refresh token for the user when no token is supplied. The client clears its stored session at the same time.

### Error handling and logging

`app/core/handlers.py` registers handlers for application errors, request-validation errors, Starlette HTTP exceptions, database integrity errors, generic SQLAlchemy errors and unhandled exceptions. Internal details and stack traces are logged server-side; clients only ever receive a safe message and an error code. A middleware logs every request with its method, path, status and a request id, which is also returned in the `X-Request-ID` response header.

---

## 6. Database schema

```
users 1 ──────────< projects          (owner_id)
users >──< project_members >──< projects
projects 1 ───────< tasks             (project_id)
users 1 ──────────< tasks             (created_by)
users 1 ──────────< tasks             (assignee_id, nullable)
users 1 ──────────< refresh_tokens    (user_id)
```

**users** — `id`, `name`, `email` (unique index), `password_hash`, `created_at`, `updated_at`

**projects** — `id`, `name`, `description`, `owner_id` → `users.id` (`ON DELETE CASCADE`, indexed), `created_at`, `updated_at`

**project_members** — `id`, `project_id` → `projects.id` (`CASCADE`, indexed), `user_id` → `users.id` (`CASCADE`, indexed), `joined_at`, unique constraint on `(project_id, user_id)`. This join table models the many-to-many relationship between users and projects and makes duplicate membership impossible at the database level.

**tasks** — `id`, `project_id` → `projects.id` (`CASCADE`, indexed), `title`, `description`, `created_by` → `users.id` (`CASCADE`, indexed), `assignee_id` → `users.id` (`ON DELETE SET NULL`, nullable, indexed), `status` enum, `priority` enum, `due_date`, `created_at`, `updated_at`

**refresh_tokens** — `id`, `user_id` → `users.id` (`CASCADE`, indexed), `jti` (unique index), `expires_at`, `revoked_at`, `created_at`

Indexes were chosen from the actual query patterns rather than added to every column: `users.email` for login, `projects.owner_id` for ownership checks, both `project_members` foreign keys for membership and visibility lookups, and `tasks.project_id`, `tasks.status`, `tasks.priority` and `tasks.assignee_id` for the filtered, paginated task listing.

Status and priority are stored as database enums so invalid values are rejected by PostgreSQL as well as by Pydantic. The schema is created exclusively through the Alembic migration in `backend/alembic/versions/0001_initial_schema.py`; the application never calls `create_all` at startup, and the migration is verified against the ORM metadata in CI.

---

## 7. PBAC implementation

### Why PBAC rather than RBAC

RBAC answers "what role does this user have?", which cannot express the rules this assignment requires. "A task may be updated by its creator or its assignee" and "a task may only be deleted when its status is Todo and the requester owns the project" depend on the relationship between the user and that specific resource, and on the resource's own state. A role label carries neither. PBAC evaluates the triple *(subject, action, resource attributes)*, so each rule is expressed exactly as the specification words it. There is no role column anywhere in the schema.

### The single entry point

```python
from app.authorization import Action, authorize, project_resource

authorize(user, Action.PROJECT_UPDATE, project_resource(project, member_ids))
```

`authorize` raises `AuthorizationDeniedError` (HTTP 403) when the decision is deny, and returns the `Decision` when it is allow. `check(...)` returns the same `Decision` without raising, which is what the task-completion rule uses so it can surface a validation-style message.

### Module layout

| File | Responsibility |
| --- | --- |
| `actions.py` | The `Action` and `ResourceType` enumerations — the complete vocabulary of protected operations |
| `resources.py` | `AuthorizationSubject`, `AuthorizationResource` and the builders that turn ORM objects into flat attribute dictionaries |
| `project_policies.py` | Condition functions and messages for project resources |
| `task_policies.py` | Condition functions and messages for task resources, including the definition of required task information |
| `policy_engine.py` | Loads and validates the policy document, indexes policies by `(action, resource_type)`, evaluates decisions, exposes `authorize` / `check` |
| `policies.yaml` | The declarative policy document |
| `scopes.py` | Visibility helpers that apply the same membership rule to collection queries |
| `authorization_errors.py` | `AuthorizationDeniedError`, `TaskCompletionNotAllowedError`, `PolicyConfigurationError` |

### How a decision is reached

1. A service loads the resource. A missing resource produces `404` before any authorization work, so the API never leaks existence through an authorization error.
2. The service builds an `AuthorizationResource`: the resource type, its id and the attributes the policies need (owner id, member ids, creator, assignee, status, title, description).
3. The engine selects the policies registered for that `(action, resource_type)` pair.
4. `deny` policies are evaluated first — an explicit deny always wins.
5. Each `allow` policy is evaluated. Conditions inside one policy are combined with **AND**; separate policies for the same action act as **OR**. The first fully satisfied policy allows the request.
6. If nothing matches, the document's `default_effect` (`deny`) applies, and the names of the unmet conditions are returned so the client can be told precisely what was missing.

Unknown actions, unknown resource types, unknown condition names and invalid effects are rejected when the document is loaded at startup, so a typo in the policy file cannot silently open or close access.

### The mandatory policies

| Requirement | Policy id | Conditions |
| --- | --- | --- |
| A user can only view projects they are a member of | `project.view.member` | `is_project_member` |
| Only the project owner may update project details | `project.update.owner` | `is_project_owner` |
| Only the project owner may delete a project | `project.delete.owner` | `is_project_owner` |
| Only project members may create tasks | `task.create.project_member` | `is_task_project_member` |
| A task may be updated by its creator **or** its assignee | `task.update.creator`, `task.update.assignee` | `is_task_creator` / `is_task_assignee` |
| A task may be deleted only when its status is Todo **and** the requester owns the project | `task.delete.todo_and_project_owner` | `task_status_is_todo`, `is_task_project_owner` |
| A task may be completed only when it has an assignee **and** all required information | `task.complete.assigned_and_complete` | `task_has_assignee`, `task_required_fields_completed` |

Three further policies cover operations the specification implies but does not list explicitly: `project.create.authenticated`, `project.view_members.member`, `project.add_member.owner`, `project.remove_member.owner` and `task.view.project_member`.

### Configurable policies (bonus)

Policies live in `app/authorization/policies.yaml` and are loaded through `POLICY_FILE`, so the authorization model can be changed without touching application code:

```yaml
- id: task.delete.todo_and_project_owner
  description: A task may only be deleted when its status is Todo and the requester owns the project.
  action: task:delete
  resource_type: task
  effect: allow
  conditions:
    - task_status_is_todo
    - is_task_project_owner
```

Letting project owners update any task in their project, for example, is one extra block in this file and no Python change at all. The condition functions are the only code-level primitives; they are deliberately small, pure predicates over `(subject, resource)`.

### Collection queries

A single resource is authorized per object. Collections (`GET /api/projects`, `GET /api/tasks`, the dashboard) cannot load every row to authorize it individually, so `scopes.py` holds the query-level counterpart of the visibility policy: every collection query is restricted to the projects the requester has a membership record for. Because both paths derive from the same membership rule, task search can never surface a task from a project the user cannot view — there is a test for exactly that.

### How denials are reported

| Situation | Status | Error code |
| --- | --- | --- |
| Missing, invalid or expired token | 401 | `authentication_failed` |
| Policy denied the action | 403 | `authorization_denied` |
| Resource does not exist | 404 | `resource_not_found` |
| Duplicate email, duplicate member, owner removal | 409 | `conflict` |
| Payload or query validation failure | 422 | `validation_failed` |
| Task-completion policy not satisfied | 422 | `task_completion_not_allowed` |

The task-completion rule is the one policy deliberately surfaced as `422` rather than `403`: the requester is permitted to update the task, but the task's own data does not yet satisfy the transition, which is a validation outcome rather than a permission outcome. The response lists the unmet conditions so the UI can explain what to fix.

---

## 8. API documentation

Interactive documentation is generated by FastAPI and includes every schema, query parameter and authentication requirement:

- Swagger UI — http://localhost:8000/docs
- ReDoc — http://localhost:8000/redoc
- OpenAPI JSON — http://localhost:8000/openapi.json

A Postman collection is committed at `docs/ARTH_Project_Management_Platform.postman_collection.json`. Import it, run **Authentication → Login**, and the access and refresh tokens are stored into collection variables automatically for every other request.

### Endpoint reference

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| GET | `/api/health` | Service health | Public |
| POST | `/api/auth/register` | Register a user | Public |
| POST | `/api/auth/login` | Log in, receive tokens | Public |
| POST | `/api/auth/refresh` | Rotate the refresh token | Valid refresh token |
| POST | `/api/auth/logout` | Revoke refresh tokens | Authenticated |
| GET | `/api/auth/me` | Current user | Authenticated |
| GET | `/api/auth/users` | Search users to add as members | Authenticated |
| POST | `/api/projects` | Create a project | `project:create` |
| GET | `/api/projects` | List projects the user belongs to | Membership scope |
| GET | `/api/projects/{id}` | Project detail with members | `project:view` |
| PUT | `/api/projects/{id}` | Update a project | `project:update` |
| DELETE | `/api/projects/{id}` | Delete a project | `project:delete` |
| GET | `/api/projects/{id}/members` | List members | `project:view_members` |
| POST | `/api/projects/{id}/members` | Add a member | `project:add_member` |
| DELETE | `/api/projects/{id}/members/{user_id}` | Remove a member | `project:remove_member` |
| POST | `/api/projects/{id}/tasks` | Create a task | `task:create` |
| GET | `/api/projects/{id}/tasks` | Project tasks, filtered and paginated | `project:view` |
| GET | `/api/tasks` | Search, filter and paginate tasks | Membership scope |
| GET | `/api/tasks/{id}` | Task detail | `task:view` |
| PUT | `/api/tasks/{id}` | Update a task | `task:update` (+ `task:complete`) |
| PATCH | `/api/tasks/{id}` | Partially update a task | `task:update` (+ `task:complete`) |
| DELETE | `/api/tasks/{id}` | Delete a task | `task:delete` |
| GET | `/api/dashboard/stats` | Dashboard statistics | Membership scope |
| GET | `/api/dashboard/overview` | Statistics plus recent projects and tasks | Membership scope |

### Task query parameters

`GET /api/tasks` and `GET /api/projects/{id}/tasks` accept `search`, `status`, `priority`, `project_id` (collection endpoint only), `assigned_to_me`, `page` and `limit` (1–100, default 10), and all of them can be combined:

```
GET /api/tasks?search=login&status=Todo&priority=High&assigned_to_me=true&page=1&limit=10
```

---

## 9. Testing

```bash
cd backend
pytest                 # 74 tests
pytest -v              # per-test output
pytest --cov=app       # with coverage
```

The suite runs against an in-memory SQLite database with foreign-key enforcement enabled, through FastAPI's `TestClient`, so no PostgreSQL instance is required.

| File | Coverage |
| --- | --- |
| `test_auth.py` | Registration validation and duplicates, login, invalid credentials, missing/invalid tokens, refresh rotation and replay, logout revocation, anonymous access to protected endpoints |
| `test_projects.py` | Project CRUD, visibility for members and non-members, owner-only update and delete, cascade deletion, member add/list/remove, duplicate members, owner removal, task unassignment on member removal |
| `test_tasks.py` | Task creation by members and non-members, assignee membership validation, updates by creator and assignee and by unrelated members, delete conditions, every task-completion path, search, both filters, combined filters, pagination, cross-project isolation |
| `test_authorization.py` | Unit tests of the policy engine: all seven mandatory policies, explicit deny precedence, default deny for unknown actions, policy-document validation, and a reconfigured engine proving policies are data rather than code |
| `test_dashboard.py` | Statistics arithmetic, the active-project definition, visibility scoping, overview payload |
| `test_end_to_end.py` | The full two-user collaboration workflow from registration to completion, including rejected operations |

Both successful and rejected authorization decisions are asserted; roughly half the assertions check that unauthorized operations are refused.

CI (`.github/workflows/ci.yml`) installs backend dependencies, runs the migration, runs pytest, installs client dependencies, builds the client, and builds both Docker images on every push and pull request against `main`.

---

## 10. Assumptions

The specification leaves some decisions open. These are the choices made and why.

1. **Project owners are automatically members.** Creating a project inserts a `project_members` row for the creator, so one membership check answers the visibility question for owners and members alike, and `GET /api/projects` needs no `OR owner_id = me` branch.
2. **Only the project owner manages membership.** Membership changes who can see the project, so they are treated like a project update, which the specification restricts to the owner.
3. **An assignee must be a member of the task's project.** Assigning work to someone who cannot open the project would be inconsistent, so a non-member assignee is rejected with `422`.
4. **"All required task information" means a non-empty title and description.** The title is mandatory at creation, the description is optional, so this makes the completion rule a real check: a task cannot be closed while it is undocumented. The constant lives in `REQUIRED_TASK_FIELDS` in `task_policies.py` and is the single place to change it. The due date is intentionally excluded so a task without a planned date can still be completed.
5. **Active projects** are projects with at least one task that is not `Completed`. **Pending tasks** are tasks whose status is not `Completed`. A project with no tasks at all is therefore not active.
6. **Deleting a project cascades.** Its memberships and tasks are removed through `ON DELETE CASCADE` at the database level rather than application-level loops, which keeps the delete atomic.
7. **Removing a member unassigns their tasks** in that project (`assignee_id` becomes `NULL`) instead of deleting the work. The task history and its creator are preserved, and the owner can reassign it. Those tasks can no longer be completed until a new assignee is chosen, which follows from the completion policy.
8. **New tasks always start in `Todo`.** The status is not accepted at creation, which keeps the delete policy meaningful.
9. **Logout is server-side for refresh tokens, client-side for the access token.** See the trade-offs below.
10. **Any authenticated user may create a project** and becomes its owner. There is no separate provisioning step.

---

## 11. Trade-offs

**JWT storage in the browser.** Tokens are kept in `localStorage`, which is vulnerable to XSS. The more secure option is an `HttpOnly; Secure; SameSite` cookie pair with CSRF protection. `localStorage` was chosen to keep the assignment's client and API independently runnable and documented honestly rather than silently; the access token's short lifetime, server-side refresh revocation and rotation on every refresh limit the blast radius. In production this would move to cookies.

**Stateless access tokens, stateful refresh tokens.** Validating an access token requires no database round trip, which keeps every request cheap, but it also means an access token stays valid until it expires. Rather than add a blocklist check to every request, access tokens are short-lived (30 minutes by default) and only refresh tokens are tracked in the database, where logout and rotation can revoke them.

**Task completion returns 422, not 403.** Arguably a policy denial should always be `403`. The requester here is permitted to update the task; the task's data is incomplete. `422` with the unmet conditions is more useful to a client, and the decision still comes from the same policy engine rather than from scattered validation code.

**Authorization is decoupled from the ORM.** Services must build an attribute dictionary before asking for a decision, which is a little extra code per call site. In exchange the policy engine is pure, has no database dependency, and can be unit-tested exhaustively without fixtures — which is where most of the authorization test value sits.

**Collection visibility is enforced in the query, not per row.** Authorizing every row of a paginated listing individually would mean loading rows the user cannot see. Collections are therefore scoped through `scopes.py`, which derives from the same membership rule, and a dedicated test asserts that search cannot leak tasks across the boundary.

**Full project detail on one endpoint.** `GET /api/projects/{id}` returns members and aggregate counts in a single response to keep the client simple at the cost of a slightly larger payload and a few aggregate queries. The counts use grouped aggregates rather than per-project queries, so project listings stay at a constant number of queries regardless of how many projects are returned.

**React state without a data library.** State is held in small hooks (`useAsync`, `useDebouncedValue`) and two contexts rather than Redux or TanStack Query. For an application of this size that keeps the dependency list to four runtime packages; a larger application would benefit from a proper caching layer.

**Drag-and-drop uses the native HTML5 API.** No drag-and-drop dependency was added. It keeps the bundle small and works on desktop pointers; the status dropdown on every card is the accessible path and the one that works on touch devices.

**Integer primary keys.** Sequential integers are smaller, faster to index and easier to read in a reviewer's URL bar than UUIDs, at the cost of being enumerable. Because every object access is authorized, guessing an id yields `403` rather than data.

---

## 12. Repository structure

```
arth-project-management-platform/
├── backend/
│   ├── app/
│   │   ├── core/            config, logging, security, exceptions, handlers
│   │   ├── database/        declarative base, engine, session management
│   │   ├── models/          users, projects, project members, tasks, refresh tokens
│   │   ├── schemas/         Pydantic request/response models, response envelope
│   │   ├── routers/         auth, projects, tasks, dashboard, health
│   │   ├── services/        auth, project, task and dashboard business logic
│   │   ├── authorization/   PBAC engine, conditions, policies.yaml, scopes
│   │   ├── tests/           pytest suites
│   │   ├── dependencies.py  authentication dependency
│   │   └── main.py          application factory
│   ├── alembic/             migration environment and versions
│   ├── requirements.txt
│   ├── entrypoint.sh        migrate, then serve
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/      cards, board, forms, modals, states, pagination
│   │   ├── pages/           login, register, dashboard, projects, project detail, task detail, my tasks
│   │   ├── layouts/         application shell and authentication shell
│   │   ├── services/        axios client with token refresh, API modules
│   │   ├── context/         authentication and toast providers
│   │   ├── hooks/           useAuth, useToast, useAsync, useDebouncedValue
│   │   └── utils/           constants, storage, formatting, validators
│   ├── nginx.conf
│   ├── Dockerfile
│   └── .env.example
├── docs/
│   ├── architecture.md
│   └── ARTH_Project_Management_Platform.postman_collection.json
├── .github/workflows/ci.yml
├── docker-compose.yml
├── .env.example
└── README.md
```
