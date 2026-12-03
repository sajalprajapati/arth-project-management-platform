from pydantic import BaseModel

from app.schemas.project import ProjectSummary
from app.schemas.task import TaskRead


class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int


class DashboardOverview(BaseModel):
    stats: DashboardStats
    recent_projects: list[ProjectSummary]
    recent_tasks: list[TaskRead]
