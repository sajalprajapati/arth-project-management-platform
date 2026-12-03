from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User


def visible_project_ids(db: Session, user: User) -> list[int]:
    statement = select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    return list(db.scalars(statement).all())


def visible_projects_statement(user: User):
    return (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
    )


def project_member_ids(db: Session, project_id: int) -> set[int]:
    statement = select(ProjectMember.user_id).where(ProjectMember.project_id == project_id)
    return set(db.scalars(statement).all())
