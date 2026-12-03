from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.enums import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import ApiResponse, MessageData, Page
from app.schemas.task import TaskRead, TaskUpdate
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get(
    "",
    response_model=ApiResponse[Page[TaskRead]],
    summary="Search, filter and paginate tasks across accessible projects",
)
def list_tasks(
    search: str | None = Query(default=None, max_length=200),
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = None,
    project_id: int | None = Query(default=None, ge=1),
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


@router.get("/{task_id}", response_model=ApiResponse[TaskRead], summary="Get a single task")
def get_task(
    task_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[TaskRead]:
    task = task_service.get_task(db, current_user, task_id)
    return ApiResponse[TaskRead](message="Task retrieved successfully.", data=task)


@router.put("/{task_id}", response_model=ApiResponse[TaskRead], summary="Update a task")
def update_task(
    payload: TaskUpdate,
    task_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[TaskRead]:
    task = task_service.update_task(db, current_user, task_id, payload)
    return ApiResponse[TaskRead](message="Task updated successfully.", data=task)


@router.patch("/{task_id}", response_model=ApiResponse[TaskRead], summary="Partially update a task")
def patch_task(
    payload: TaskUpdate,
    task_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[TaskRead]:
    task = task_service.update_task(db, current_user, task_id, payload)
    return ApiResponse[TaskRead](message="Task updated successfully.", data=task)


@router.delete("/{task_id}", response_model=ApiResponse[MessageData], summary="Delete a task")
def delete_task(
    task_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[MessageData]:
    task_service.delete_task(db, current_user, task_id)
    return ApiResponse[MessageData](
        message="Task deleted successfully.",
        data=MessageData(detail="The task has been removed."),
    )
