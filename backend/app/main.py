from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.authorization import get_policy_engine
from app.core.config import settings
from app.core.handlers import register_exception_handlers, register_request_logging
from app.core.logging_config import configure_logging, get_logger
from app.routers import auth, dashboard, health, projects, tasks

API_PREFIX = "/api"

DESCRIPTION = """
Project management platform API with JWT authentication and centralized
Policy-Based Access Control (PBAC).

Authorization decisions are taken by a single policy engine through
`authorize(user, action, resource)`. Policies are declared in
`app/authorization/policies.yaml`.
"""


logger = get_logger("startup")


@asynccontextmanager
async def lifespan(application: FastAPI):
    engine = get_policy_engine()
    logger.info(
        "%s started | environment=%s policies=%d",
        settings.app_name,
        settings.environment,
        len(engine.policies),
    )
    yield


def create_app() -> FastAPI:
    configure_logging()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    register_request_logging(application)
    register_exception_handlers(application)

    application.include_router(health.router, prefix=API_PREFIX)
    application.include_router(auth.router, prefix=API_PREFIX)
    application.include_router(projects.router, prefix=API_PREFIX)
    application.include_router(tasks.router, prefix=API_PREFIX)
    application.include_router(dashboard.router, prefix=API_PREFIX)

    return application


app = create_app()
