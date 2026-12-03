# Architecture

## System context

```
            ┌───────────────────────────┐
            │          Browser          │
            └─────────────┬─────────────┘
                          │ HTTPS / JSON
            ┌─────────────▼─────────────┐
            │  frontend container       │
            │  nginx + React build      │
            │  proxies /api → backend   │
            └─────────────┬─────────────┘
                          │
            ┌─────────────▼─────────────┐
            │  backend container        │
            │  uvicorn + FastAPI        │
            │  alembic upgrade on boot  │
            └─────────────┬─────────────┘
                          │ psycopg2
            ┌─────────────▼─────────────┐
            │  db container             │
            │  PostgreSQL 16 + volume   │
            └───────────────────────────┘
```

## Request pipeline

```
HTTP request
   │
   ├─ CORS middleware
   ├─ request logging middleware (assigns X-Request-ID)
   │
   ├─ router
   │     ├─ Pydantic validates the body and query parameters   → 422 on failure
   │     └─ get_current_user validates the JWT                 → 401 on failure
   │
   ├─ service
   │     ├─ load the resource                                  → 404 when missing
   │     ├─ build the authorization resource attributes
   │     ├─ authorize(user, action, resource)                  → 403 on deny
   │     └─ perform the database work
   │
   ├─ response envelope { success, message, data }
   └─ exception handlers map every error to { success, error }
```

## Authorization data flow

```
service                      authorization layer                   policy document
───────                      ───────────────────                   ───────────────
project / task ORM object
        │
        ├─ project_resource(project, member_ids)
        │  task_resource(task, project, member_ids)
        │         │
        │         ▼
        │  AuthorizationResource
        │    type:       "project" | "task"
        │    id:         int | None
        │    attributes: owner_id, member_ids, created_by,
        │                assignee_id, status, title, description
        │
user ───┴─ subject_from_user(user) ─► AuthorizationSubject(id, email)
                  │
                  ▼
          PolicyEngine.evaluate(subject, action, resource)
                  │
                  ├─ index lookup by (action, resource_type) ◄──── policies.yaml
                  ├─ deny policies first (explicit deny wins)
                  ├─ allow policies: conditions AND-ed inside a policy,
                  │                  policies OR-ed across the same action
                  └─ otherwise default_effect: deny
                  │
                  ▼
          Decision(allowed, policy_id, failed_conditions)
                  │
                  ├─ allowed  → the service continues
                  └─ denied   → AuthorizationDeniedError (403)
                                or TaskCompletionNotAllowedError (422)
```

## Entity relationships

```
┌──────────────┐          ┌──────────────────┐          ┌──────────────┐
│    users     │          │ project_members  │          │   projects   │
├──────────────┤          ├──────────────────┤          ├──────────────┤
│ id (PK)      │─────────<│ user_id (FK)     │          │ id (PK)      │
│ name         │          │ project_id (FK)  │>─────────│ name         │
│ email (UQ)   │          │ joined_at        │          │ description  │
│ password_hash│          │ UQ(project,user) │          │ owner_id (FK)│
│ created_at   │          └──────────────────┘          │ created_at   │
│ updated_at   │                                        │ updated_at   │
└──────┬───────┘                                        └──────┬───────┘
       │                                                       │
       │  created_by                                           │ project_id
       │  assignee_id (nullable, SET NULL)                     │ (CASCADE)
       │                     ┌──────────────┐                  │
       └────────────────────<│    tasks     │>─────────────────┘
       │                     ├──────────────┤
       │                     │ id (PK)      │
       │                     │ project_id   │
       │                     │ title        │
       │                     │ description  │
       │                     │ created_by   │
       │                     │ assignee_id  │
       │                     │ status       │
       │                     │ priority     │
       │                     │ due_date     │
       │                     │ created_at   │
       │                     │ updated_at   │
       │                     └──────────────┘
       │
       │  user_id (CASCADE)
       │                     ┌──────────────┐
       └────────────────────<│refresh_tokens│
                             ├──────────────┤
                             │ id (PK)      │
                             │ user_id (FK) │
                             │ jti (UQ)     │
                             │ expires_at   │
                             │ revoked_at   │
                             │ created_at   │
                             └──────────────┘
```

## Client structure

```
main.jsx
 └─ BrowserRouter
     └─ ToastProvider
         └─ AuthProvider            session state, token refresh handler
             └─ App                 route table
                 ├─ AuthLayout      /login, /register
                 └─ ProtectedRoute  redirects unauthenticated users
                     └─ AppLayout   navbar + sidebar + content
                         ├─ /dashboard          statistics, recent projects and tasks
                         ├─ /projects           listing, create modal, client-side search
                         ├─ /projects/:id       detail, members, kanban board, filters, pagination
                         ├─ /my-tasks          cross-project task list
                         └─ /tasks/:id          task detail, status control, edit modal
```

Axios holds one request interceptor that attaches the access token and one response interceptor that, on a `401`, performs a single refresh attempt, retries the original request, and otherwise clears the session and signals the auth provider.

## Deployment notes

- The backend container runs `alembic upgrade head` before `uvicorn`, so a fresh database is schema-ready on first boot and an existing one is migrated in place.
- The database service exposes a `pg_isready` health check and the backend waits on `service_healthy`, which removes the race between container start and database readiness.
- PostgreSQL data lives in the `postgres_data` named volume, so restarts preserve data.
- In Docker the client is served by nginx, which proxies `/api`, `/docs` and `/openapi.json` to the backend by service name. Browser requests are therefore same-origin and CORS is only needed for the Vite dev server.
