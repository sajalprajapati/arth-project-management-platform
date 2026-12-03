from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.authorization import (
    Action,
    authorize,
    project_member_ids,
    project_resource,
    project_scope_resource,
    visible_projects_statement,
)
from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.core.logging_config import get_logger
from app.models.enums import TaskStatus
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectMemberRead,
    ProjectSummary,
    ProjectUpdate,
)
from app.schemas.user import UserPublic

logger = get_logger("projects")


def get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.scalars(
        select(Project).options(joinedload(Project.owner)).where(Project.id == project_id)
    ).first()
    if project is None:
        raise ResourceNotFoundError("The requested project was not found.")
    return project


def load_project_for(db: Session, user: User, project_id: int, action: Action) -> Project:
    project = get_project_or_404(db, project_id)
    member_ids = project_member_ids(db, project.id)
    authorize(user, action, project_resource(project, member_ids))
    return project


def _counts_for_projects(db: Session, project_ids: list[int]) -> dict[str, dict[int, int]]:
    empty: dict[int, int] = {}
    if not project_ids:
        return {"members": empty, "tasks": empty, "completed": empty}

    member_rows = db.execute(
        select(ProjectMember.project_id, func.count(ProjectMember.id))
        .where(ProjectMember.project_id.in_(project_ids))
        .group_by(ProjectMember.project_id)
    ).all()
    task_rows = db.execute(
        select(Task.project_id, func.count(Task.id))
        .where(Task.project_id.in_(project_ids))
        .group_by(Task.project_id)
    ).all()
    completed_rows = db.execute(
        select(Task.project_id, func.count(Task.id))
        .where(Task.project_id.in_(project_ids), Task.status == TaskStatus.COMPLETED)
        .group_by(Task.project_id)
    ).all()

    return {
        "members": {row[0]: row[1] for row in member_rows},
        "tasks": {row[0]: row[1] for row in task_rows},
        "completed": {row[0]: row[1] for row in completed_rows},
    }


def build_summary(
    project: Project,
    user: User,
    member_count: int,
    task_count: int,
    completed_task_count: int,
) -> ProjectSummary:
    return ProjectSummary(
        id=project.id,
        name=project.name,
        description=project.description,
        owner=UserPublic.model_validate(project.owner),
        member_count=member_count,
        task_count=task_count,
        completed_task_count=completed_task_count,
        is_owner=project.owner_id == user.id,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def summarize_projects(db: Session, user: User, projects: list[Project]) -> list[ProjectSummary]:
    project_ids = [project.id for project in projects]
    counts = _counts_for_projects(db, project_ids)
    return [
        build_summary(
            project=project,
            user=user,
            member_count=counts["members"].get(project.id, 0),
            task_count=counts["tasks"].get(project.id, 0),
            completed_task_count=counts["completed"].get(project.id, 0),
        )
        for project in projects
    ]


def list_projects(db: Session, user: User) -> list[ProjectSummary]:
    projects = list(
        db.scalars(
            visible_projects_statement(user)
            .options(joinedload(Project.owner))
            .order_by(Project.created_at.desc())
        ).all()
    )
    return summarize_projects(db, user, projects)


def create_project(db: Session, user: User, payload: ProjectCreate) -> ProjectSummary:
    authorize(user, Action.PROJECT_CREATE, project_scope_resource())

    project = Project(name=payload.name, description=payload.description, owner_id=user.id)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    db.commit()
    db.refresh(project)

    logger.info("project created | project_id=%s owner_id=%s", project.id, user.id)
    return build_summary(project, user, member_count=1, task_count=0, completed_task_count=0)


def get_project_detail(db: Session, user: User, project_id: int) -> ProjectDetail:
    project = load_project_for(db, user, project_id, Action.PROJECT_VIEW)
    counts = _counts_for_projects(db, [project.id])
    summary = build_summary(
        project=project,
        user=user,
        member_count=counts["members"].get(project.id, 0),
        task_count=counts["tasks"].get(project.id, 0),
        completed_task_count=counts["completed"].get(project.id, 0),
    )
    return ProjectDetail(**summary.model_dump(), members=list_members(db, user, project_id))


def update_project(
    db: Session, user: User, project_id: int, payload: ProjectUpdate
) -> ProjectSummary:
    project = load_project_for(db, user, project_id, Action.PROJECT_UPDATE)
    changes = payload.model_dump(exclude_unset=True)

    if "name" in changes and changes["name"] is not None:
        project.name = changes["name"]
    if "description" in changes:
        project.description = changes["description"]

    db.add(project)
    db.commit()
    db.refresh(project)

    counts = _counts_for_projects(db, [project.id])
    logger.info("project updated | project_id=%s user_id=%s", project.id, user.id)
    return build_summary(
        project=project,
        user=user,
        member_count=counts["members"].get(project.id, 0),
        task_count=counts["tasks"].get(project.id, 0),
        completed_task_count=counts["completed"].get(project.id, 0),
    )


def delete_project(db: Session, user: User, project_id: int) -> None:
    project = load_project_for(db, user, project_id, Action.PROJECT_DELETE)
    db.delete(project)
    db.commit()
    logger.info("project deleted | project_id=%s user_id=%s", project_id, user.id)


def list_members(db: Session, user: User, project_id: int) -> list[ProjectMemberRead]:
    project = load_project_for(db, user, project_id, Action.PROJECT_VIEW_MEMBERS)
    memberships = list(
        db.scalars(
            select(ProjectMember)
            .options(joinedload(ProjectMember.user))
            .where(ProjectMember.project_id == project.id)
            .order_by(ProjectMember.joined_at.asc())
        ).all()
    )
    return [
        ProjectMemberRead(
            user=UserPublic.model_validate(membership.user),
            joined_at=membership.joined_at,
            is_owner=membership.user_id == project.owner_id,
        )
        for membership in memberships
    ]


def add_member(
    db: Session,
    user: User,
    project_id: int,
    target_user_id: int | None,
    target_email: str | None,
) -> list[ProjectMemberRead]:
    project = load_project_for(db, user, project_id, Action.PROJECT_ADD_MEMBER)

    if target_user_id is None and not target_email:
        raise ConflictError("Provide either a user id or an email address to add a member.")

    statement = select(User)
    if target_user_id is not None:
        statement = statement.where(User.id == target_user_id)
    else:
        statement = statement.where(User.email == (target_email or "").lower())

    target = db.scalars(statement).first()
    if target is None:
        raise ResourceNotFoundError("No registered user matches the supplied details.")

    existing = db.scalars(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id, ProjectMember.user_id == target.id
        )
    ).first()
    if existing is not None:
        raise ConflictError("This user is already a member of the project.")

    db.add(ProjectMember(project_id=project.id, user_id=target.id))
    db.commit()
    logger.info("member added | project_id=%s user_id=%s", project.id, target.id)
    return list_members(db, user, project_id)


def remove_member(
    db: Session, user: User, project_id: int, target_user_id: int
) -> list[ProjectMemberRead]:
    project = load_project_for(db, user, project_id, Action.PROJECT_REMOVE_MEMBER)

    if target_user_id == project.owner_id:
        raise ConflictError("The project owner cannot be removed from the project.")

    membership = db.scalars(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id, ProjectMember.user_id == target_user_id
        )
    ).first()
    if membership is None:
        raise ResourceNotFoundError("This user is not a member of the project.")

    assigned_tasks = list(
        db.scalars(
            select(Task).where(Task.project_id == project.id, Task.assignee_id == target_user_id)
        ).all()
    )
    for task in assigned_tasks:
        task.assignee_id = None
        db.add(task)

    db.delete(membership)
    db.commit()
    logger.info(
        "member removed | project_id=%s user_id=%s unassigned_tasks=%d",
        project.id,
        target_user_id,
        len(assigned_tasks),
    )
    return list_members(db, user, project_id)
