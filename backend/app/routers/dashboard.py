from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import DashboardOverview, DashboardStats
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/stats", response_model=ApiResponse[DashboardStats], summary="Get dashboard statistics"
)
def get_stats(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> ApiResponse[DashboardStats]:
    overview = dashboard_service.get_dashboard_overview(db, current_user)
    return ApiResponse[DashboardStats](
        message="Dashboard statistics retrieved successfully.", data=overview.stats
    )


@router.get(
    "/overview",
    response_model=ApiResponse[DashboardOverview],
    summary="Get dashboard statistics with recent projects and tasks",
)
def get_overview(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> ApiResponse[DashboardOverview]:
    overview = dashboard_service.get_dashboard_overview(db, current_user)
    return ApiResponse[DashboardOverview](
        message="Dashboard overview retrieved successfully.", data=overview
    )
