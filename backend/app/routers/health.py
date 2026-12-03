from fastapi import APIRouter

from app.core.config import settings
from app.schemas.common import ApiResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=ApiResponse[dict], summary="Service health check")
def health() -> ApiResponse[dict]:
    return ApiResponse[dict](
        message="Service is healthy.",
        data={
            "status": "ok",
            "environment": settings.environment,
            "version": settings.app_version,
        },
    )
