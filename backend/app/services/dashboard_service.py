from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.authorization import visible_project_ids
from app.models.enums import TaskStatus
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.dashboard import DashboardOverview, DashboardStats
from app.services.project_service import summarize_projects
from app.services.task_service import task_query, to_task_read

RECENT_LIMIT = 5


def get_dashboard_overview(db: Session, user: User) -> DashboardOverview:
    project_ids = visible_project_ids(db, user)

    if not project_ids:
        return DashboardOverview(
            stats=DashboardStats(
                total_projects=0,
                active_projects=0,
                total_tasks=0,
                completed_tasks=0,
                pending_tasks=0,
            ),
            recent_projects=[],
            recent_tasks=[],
        )

    total_tasks = db.scalar(select(func.count(Task.id)).where(Task.project_id.in_(project_ids))) or 0
    completed_tasks = (
        db.scalar(
            select(func.count(Task.id)).where(
                Task.project_id.in_(project_ids), Task.status == TaskStatus.COMPLETED
            )
        )
        or 0
    )
    active_projects = (
        db.scalar(
            select(func.count(func.distinct(Task.project_id))).where(
                Task.project_id.in_(project_ids), Task.status != TaskStatus.COMPLETED
            )
        )
        or 0
    )

    stats = DashboardStats(
        total_projects=len(project_ids),
        active_projects=active_projects,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=total_tasks - completed_tasks,
    )

    recent_projects = list(
        db.scalars(
            select(Project)
            .options(joinedload(Project.owner))
            .where(Project.id.in_(project_ids))
            .order_by(Project.created_at.desc())
            .limit(RECENT_LIMIT)
        ).all()
    )
    recent_tasks = list(
        db.scalars(
            task_query()
            .where(Task.project_id.in_(project_ids))
            .order_by(Task.created_at.desc(), Task.id.desc())
            .limit(RECENT_LIMIT)
        ).all()
    )

    return DashboardOverview(
        stats=stats,
        recent_projects=summarize_projects(db, user, recent_projects),
        recent_tasks=[to_task_read(task) for task in recent_tasks],
    )
