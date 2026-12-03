from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.enums import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import ApiResponse, MessageData, Page
from app.schemas.project import (
    AddMemberRequest,
    ProjectCreate,
    ProjectDetail,
    ProjectMemberRead,
    ProjectSummary,
    ProjectUpdate,
)
from app.schemas.task import TaskCreate, TaskRead
from app.services import project_service, task_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ApiResponse[ProjectSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[ProjectSummary]:
    project = project_service.create_project(db, current_user, payload)
    return ApiResponse[ProjectSummary](message="Project created successfully.", data=project)


@router.get(
    "",
    response_model=ApiResponse[list[ProjectSummary]],
    summary="List the projects the user is a member of",
)
def list_projects(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> ApiResponse[list[ProjectSummary]]:
    projects = project_service.list_projects(db, current_user)
    return ApiResponse[list[ProjectSummary]](
        message="Projects retrieved successfully.", data=projects
    )


@router.get(
    "/{project_id}", response_model=ApiResponse[ProjectDetail], summary="Get a single project"
)
def get_project(
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[ProjectDetail]:
    project = project_service.get_project_detail(db, current_user, project_id)
    return ApiResponse[ProjectDetail](message="Project retrieved successfully.", data=project)


@router.put(
    "/{project_id}", response_model=ApiResponse[ProjectSummary], summary="Update a project"
)
def update_project(
    payload: ProjectUpdate,
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[ProjectSummary]:
    project = project_service.update_project(db, current_user, project_id, payload)
    return ApiResponse[ProjectSummary](message="Project updated successfully.", data=project)


@router.delete(
    "/{project_id}", response_model=ApiResponse[MessageData], summary="Delete a project"
)
def delete_project(
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[MessageData]:
    project_service.delete_project(db, current_user, project_id)
    return ApiResponse[MessageData](
        message="Project deleted successfully.",
        data=MessageData(detail="The project and all of its tasks have been removed."),
    )


@router.get(
    "/{project_id}/members",
    response_model=ApiResponse[list[ProjectMemberRead]],
    summary="List project members",
)
def list_members(
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[list[ProjectMemberRead]]:
    members = project_service.list_members(db, current_user, project_id)
    return ApiResponse[list[ProjectMemberRead]](
        message="Project members retrieved successfully.", data=members
    )


@router.post(
    "/{project_id}/members",
    response_model=ApiResponse[list[ProjectMemberRead]],
    status_code=status.HTTP_201_CREATED,
    summary="Add a project member",
)
def add_member(
    payload: AddMemberRequest,
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[list[ProjectMemberRead]]:
    members = project_service.add_member(
        db, current_user, project_id, payload.user_id, payload.email
    )
    return ApiResponse[list[ProjectMemberRead]](message="Member added successfully.", data=members)


@router.delete(
    "/{project_id}/members/{user_id}",
    response_model=ApiResponse[list[ProjectMemberRead]],
    summary="Remove a project member",
)
def remove_member(
    project_id: int = Path(ge=1),
    user_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[list[ProjectMemberRead]]:
    members = project_service.remove_member(db, current_user, project_id, user_id)
    return ApiResponse[list[ProjectMemberRead]](
        message="Member removed successfully.", data=members
    )


@router.post(
    "/{project_id}/tasks",
    response_model=ApiResponse[TaskRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a task inside a project",
)
def create_task(
    payload: TaskCreate,
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[TaskRead]:
    task = task_service.create_task(db, current_user, project_id, payload)
    return ApiResponse[TaskRead](message="Task created successfully.", data=task)


@router.get(
    "/{project_id}/tasks",
    response_model=ApiResponse[Page[TaskRead]],
    summary="List the tasks of a project with search, filters and pagination",
)
def list_project_tasks(
    project_id: int = Path(ge=1),
    search: str | None = Query(default=None, max_length=200),
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = None,
    assigned_to_me: bool = False,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[Page[TaskRead]]:
    result = task_service.list_tasks(
        db=db,
        user=current_user,
        project_id=project_id,
        search=search,
        status=task_status,
        priority=priority,
        assigned_to_me=assigned_to_me,
        page=page,
        limit=limit,
    )
    return ApiResponse[Page[TaskRead]](message="Tasks retrieved successfully.", data=result)
