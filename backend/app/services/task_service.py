import math

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.authorization import (
    Action,
    TaskCompletionNotAllowedError,
    authorize,
    check,
    project_member_ids,
    project_resource,
    task_draft_resource,
    task_resource,
    visible_project_ids,
)
from app.core.exceptions import ResourceNotFoundError, ValidationFailedError
from app.core.logging_config import get_logger
from app.models.enums import TaskPriority, TaskStatus
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.project_service import get_project_or_404

logger = get_logger("tasks")

MAX_PAGE_SIZE = 100


def task_query():
    return select(Task).options(
        joinedload(Task.project),
        joinedload(Task.creator),
        joinedload(Task.assignee),
    )


def to_task_read(task: Task) -> TaskRead:
    return TaskRead.model_validate(task)


def _validate_assignee(db: Session, project_id: int, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    membership = db.scalars(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == assignee_id
        )
    ).first()
    if membership is None:
        raise ValidationFailedError(
            "The selected assignee must be a member of this project.",
            details={"field": "assignee_id"},
        )


def get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.scalars(task_query().where(Task.id == task_id)).first()
    if task is None:
        raise ResourceNotFoundError("The requested task was not found.")
    return task


def load_task_for(db: Session, user: User, task_id: int, action: Action) -> Task:
    task = get_task_or_404(db, task_id)
    member_ids = project_member_ids(db, task.project_id)
    authorize(user, action, task_resource(task, task.project, member_ids))
    return task


def create_task(db: Session, user: User, project_id: int, payload: TaskCreate) -> TaskRead:
    project = get_project_or_404(db, project_id)
    member_ids = project_member_ids(db, project.id)

    authorize(
        user,
        Action.TASK_CREATE,
        task_draft_resource(
            project=project,
            member_ids=member_ids,
            created_by=user.id,
            assignee_id=payload.assignee_id,
            status=TaskStatus.TODO.value,
            title=payload.title,
            description=payload.description,
        ),
    )

    _validate_assignee(db, project.id, payload.assignee_id)

    task = Task(
        project_id=project.id,
        title=payload.title,
        description=payload.description,
        created_by=user.id,
        assignee_id=payload.assignee_id,
        priority=payload.priority,
        status=TaskStatus.TODO,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()

    logger.info("task created | task_id=%s project_id=%s user_id=%s", task.id, project.id, user.id)
    return to_task_read(get_task_or_404(db, task.id))


def list_tasks(
    db: Session,
    user: User,
    project_id: int | None = None,
    search: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assigned_to_me: bool = False,
    page: int = 1,
    limit: int = 10,
) -> Page[TaskRead]:
    page = max(page, 1)
    limit = min(max(limit, 1), MAX_PAGE_SIZE)

    if project_id is not None:
        project = get_project_or_404(db, project_id)
        member_ids = project_member_ids(db, project.id)
        authorize(user, Action.PROJECT_VIEW, project_resource(project, member_ids))
        allowed_project_ids = [project.id]
    else:
        allowed_project_ids = visible_project_ids(db, user)

    if not allowed_project_ids:
        return Page[TaskRead](items=[], page=page, limit=limit, total=0, total_pages=0)

    filters = [Task.project_id.in_(allowed_project_ids)]

    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    if status is not None:
        filters.append(Task.status == status)
    if priority is not None:
        filters.append(Task.priority == priority)
    if assigned_to_me:
        filters.append(Task.assignee_id == user.id)

    total = db.scalar(select(func.count(Task.id)).where(*filters)) or 0
    rows = list(
        db.scalars(
            task_query()
            .where(*filters)
            .order_by(Task.created_at.desc(), Task.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        ).all()
    )

    return Page[TaskRead](
        items=[to_task_read(task) for task in rows],
        page=page,
        limit=limit,
        total=total,
        total_pages=math.ceil(total / limit) if total else 0,
    )


def get_task(db: Session, user: User, task_id: int) -> TaskRead:
    return to_task_read(load_task_for(db, user, task_id, Action.TASK_VIEW))


def update_task(db: Session, user: User, task_id: int, payload: TaskUpdate) -> TaskRead:
    task = load_task_for(db, user, task_id, Action.TASK_UPDATE)
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        return to_task_read(task)

    next_title = changes.get("title", task.title) or task.title
    next_description = (
        changes["description"] if "description" in changes else task.description
    )
    next_assignee_id = changes["assignee_id"] if "assignee_id" in changes else task.assignee_id
    next_priority = changes.get("priority") or task.priority
    next_status = changes.get("status") or task.status
    next_due_date = changes["due_date"] if "due_date" in changes else task.due_date

    if "assignee_id" in changes:
        _validate_assignee(db, task.project_id, next_assignee_id)

    if next_status == TaskStatus.COMPLETED and task.status != TaskStatus.COMPLETED:
        member_ids = project_member_ids(db, task.project_id)
        decision = check(
            user,
            Action.TASK_COMPLETE,
            task_draft_resource(
                project=task.project,
                member_ids=member_ids,
                created_by=task.created_by,
                assignee_id=next_assignee_id,
                status=next_status.value,
                title=next_title,
                description=next_description,
            ),
        )
        if not decision.allowed:
            raise TaskCompletionNotAllowedError(
                message=decision.reason,
                details={
                    "action": decision.action,
                    "failed_conditions": list(decision.failed_conditions),
                },
            )

    task.title = next_title
    task.description = next_description
    task.assignee_id = next_assignee_id
    task.priority = next_priority
    task.status = next_status
    task.due_date = next_due_date

    db.add(task)
    db.commit()

    logger.info("task updated | task_id=%s user_id=%s", task.id, user.id)
    return to_task_read(get_task_or_404(db, task.id))


def delete_task(db: Session, user: User, task_id: int) -> None:
    task = load_task_for(db, user, task_id, Action.TASK_DELETE)
    db.delete(task)
    db.commit()
    logger.info("task deleted | task_id=%s user_id=%s", task_id, user.id)
