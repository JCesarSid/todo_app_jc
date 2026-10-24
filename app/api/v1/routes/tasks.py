from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.task import Priority, Status
from app.models.user import User
from app.schemas.task import TaskCreate, TaskListResponse, TaskPatch, TaskPublic, TaskUpdate
from app.services.auth import get_current_user
from app.services.task import (
    create_task,
    delete_task,
    get_task_by_id,
    get_tasks,
    patch_task,
    update_task,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    response_model=TaskPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
)
async def create(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a task for the authenticated user.

    Fields include description, module, estimation hours, priority, difficulty, status, points and notes.
    """
    task = await create_task(payload, current_user.id, db)
    return task


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks with optional filters",
)
async def list_tasks(
    module: str | None = Query(default=None, description="Filter by module name (partial match)"),
    priority: Priority | None = Query(default=None, description="Filter by priority"),
    status: Status | None = Query(default=None, description="Filter by status"),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Return a paginated list of the authenticated user's tasks.

    Filter by **module**, **priority**, and/or **status**.
    """
    return await get_tasks(
        current_user.id,
        db,
        module=module,
        priority=priority,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{task_id}",
    response_model=TaskPublic,
    summary="Get a single task by ID",
)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a specific task belonging to the authenticated user."""
    return await get_task_by_id(task_id, current_user.id, db)


@router.put(
    "/{task_id}",
    response_model=TaskPublic,
    summary="Full update of a task (PUT)",
)
async def full_update(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update any fields of a task. All body fields are optional — send only what you want to change.

    Typical use: update status, priority, module or description.
    """
    return await update_task(task_id, payload, current_user.id, db)


@router.patch(
    "/{task_id}",
    response_model=TaskPublic,
    summary="Partial update of a task (PATCH)",
)
async def partial_update(
    task_id: int,
    payload: TaskPatch,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Quick patch endpoint optimized for logging work progress.

    Accepts: **actual_working_hours**, **notes**, **status**, **points**.
    """
    return await patch_task(task_id, payload, current_user.id, db)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
async def remove_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently delete a task belonging to the authenticated user."""
    await delete_task(task_id, current_user.id, db)
