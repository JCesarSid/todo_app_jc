from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.task import Priority, Status, Task
from app.schemas.task import TaskCreate, TaskListResponse, TaskPatch, TaskPublic, TaskUpdate

logger = get_logger(__name__)


async def create_task(payload: TaskCreate, user_id: int, db: AsyncSession) -> Task:
    logger.info(
        "TASK | create | attempt | user_id=%d module=%s priority=%s difficulty=%s status=%s points=%d est_hours=%.1f",
        user_id,
        payload.module,
        payload.priority,
        payload.difficulty,
        payload.status,
        payload.points,
        payload.estimation_hours,
    )

    task = Task(user_id=user_id, **payload.model_dump())
    db.add(task)
    await db.flush()
    await db.refresh(task)

    logger.info(
        "TASK | create | success | user_id=%d task_id=%d module=%s description=%.60r",
        user_id,
        task.id,
        task.module,
        task.description,
    )
    return task


async def get_tasks(
    user_id: int,
    db: AsyncSession,
    *,
    module: str | None = None,
    priority: Priority | None = None,
    status: Status | None = None,
    page: int = 1,
    page_size: int = 20,
) -> TaskListResponse:
    logger.info(
        "TASK | list | attempt | user_id=%d module=%s priority=%s status=%s page=%d page_size=%d",
        user_id, module, priority, status, page, page_size,
    )

    query = select(Task).where(Task.user_id == user_id)
    count_query = select(func.count()).select_from(Task).where(Task.user_id == user_id)

    if module:
        query = query.where(Task.module.ilike(f"%{module}%"))
        count_query = count_query.where(Task.module.ilike(f"%{module}%"))
    if priority:
        query = query.where(Task.priority == priority)
        count_query = count_query.where(Task.priority == priority)
    if status:
        query = query.where(Task.status == status)
        count_query = count_query.where(Task.status == status)

    total = (await db.execute(count_query)).scalar_one()

    offset = (page - 1) * page_size
    query = query.order_by(Task.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    tasks = result.scalars().all()

    response = TaskListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[TaskPublic.model_validate(t) for t in tasks],
    )
    logger.info(
        "TASK | list | success | user_id=%d total=%d returned=%d page=%d",
        user_id, total, len(tasks), page,
    )
    return response


async def get_task_by_id(task_id: int, user_id: int, db: AsyncSession) -> Task:
    logger.info("TASK | get | attempt | user_id=%d task_id=%d", user_id, task_id)

    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    task = result.scalar_one_or_none()

    if not task:
        logger.warning("TASK | get | not_found | user_id=%d task_id=%d", user_id, task_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    logger.info(
        "TASK | get | success | user_id=%d task_id=%d module=%s status=%s",
        user_id, task.id, task.module, task.status,
    )
    return task


async def update_task(
    task_id: int, payload: TaskUpdate, user_id: int, db: AsyncSession
) -> Task:
    update_data = payload.model_dump(exclude_none=True)
    logger.info(
        "TASK | update (PUT) | attempt | user_id=%d task_id=%d fields=%s",
        user_id, task_id, list(update_data.keys()),
    )

    if not update_data:
        logger.warning("TASK | update (PUT) | rejected | user_id=%d task_id=%d (empty body)", user_id, task_id)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )

    task = await get_task_by_id(task_id, user_id, db)
    for field, value in update_data.items():
        setattr(task, field, value)
    await db.flush()
    await db.refresh(task)

    logger.info(
        "TASK | update (PUT) | success | user_id=%d task_id=%d updated_fields=%s",
        user_id, task.id, list(update_data.keys()),
    )
    return task


async def patch_task(
    task_id: int, payload: TaskPatch, user_id: int, db: AsyncSession
) -> Task:
    update_data = payload.model_dump(exclude_none=True)
    logger.info(
        "TASK | patch (PATCH) | attempt | user_id=%d task_id=%d fields=%s",
        user_id, task_id, list(update_data.keys()),
    )

    if not update_data:
        logger.warning("TASK | patch (PATCH) | rejected | user_id=%d task_id=%d (empty body)", user_id, task_id)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for patch",
        )

    task = await get_task_by_id(task_id, user_id, db)
    for field, value in update_data.items():
        setattr(task, field, value)
    await db.flush()
    await db.refresh(task)

    logger.info(
        "TASK | patch (PATCH) | success | user_id=%d task_id=%d actual_hours=%s notes_updated=%s",
        user_id,
        task.id,
        update_data.get("actual_working_hours", "-"),
        "yes" if "notes" in update_data else "no",
    )
    return task


async def delete_task(task_id: int, user_id: int, db: AsyncSession) -> None:
    logger.info("TASK | delete | attempt | user_id=%d task_id=%d", user_id, task_id)
    task = await get_task_by_id(task_id, user_id, db)
    await db.delete(task)
    await db.flush()
    logger.info("TASK | delete | success | user_id=%d task_id=%d module=%s", user_id, task_id, task.module)
