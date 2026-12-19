from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from task_mgmt_api.database import get_session
from task_mgmt_api.exceptions import DuplicateTaskError, InvalidDueDateError
from task_mgmt_api.repository.task import (
    create_task as create_task_repo,
)
from task_mgmt_api.repository.task import delete_task as delete_task_repo
from task_mgmt_api.repository.task import (
    get_all_tasks,
    get_task_by_id,
)
from task_mgmt_api.repository.task import update_entire_task as update_entire_task_repo
from task_mgmt_api.repository.task import (
    update_task_partialy as update_task_partialy_repo,
)
from task_mgmt_api.schema.tasks import (
    TaskCreate,
    TaskFullUpdate,
    TaskPartialUpdate,
    TaskResponse,
)
from task_mgmt_api.services.task import (
    check_task_uniqueness,
    validate_due_date,
)

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, session: AsyncSession = Depends(get_session)):
    try:
        if task.due_date is not None:
            validate_due_date(task.due_date)
        await check_task_uniqueness(task.name, task.due_date, session)
        return await create_task_repo(task, session)
    except InvalidDueDateError as ide:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"message": str(ide)},
        ) from ide
    except DuplicateTaskError as dte:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"message": str(dte)},
        ) from dte


@router.get("", response_model=list[TaskResponse], status_code=status.HTTP_200_OK)
async def get_tasks(session: AsyncSession = Depends(get_session)):
    # there's no need to try-except here b'se the maojor
    # sqlalchemy errors are handled in main.py
    tasks = await get_all_tasks(session)
    return tasks


@router.get("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def get_task_by_id_(task_id: int, session: AsyncSession = Depends(get_session)):
    # there's no need to try-except here b'se the maojor
    # sqlalchemy errors are handled in main.py
    task = await get_task_by_id(task_id, session)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Task not found"},
        )
    return task


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
async def update_entire_task(
    task_id: int, task: TaskFullUpdate, session: AsyncSession = Depends(get_session)
):
    try:
        existing_task = await get_task_by_id(task_id, session)
        if not existing_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"message": "Task not found"},
            )
        if task.due_date != existing_task.due_date:
            validate_due_date(task.due_date)
        await check_task_uniqueness(task.name, task.due_date, session, task_id)
        updated_task = await update_entire_task_repo(task_id, task, session)
        return updated_task
    except InvalidDueDateError as ide:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"message": str(ide)},
        ) from ide
    except DuplicateTaskError as dte:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": str(dte)},
        ) from dte


@router.patch("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def patch_task(
    task_id: int, task: TaskPartialUpdate, session: AsyncSession = Depends(get_session)
):
    try:
        existing_task = await get_task_by_id(task_id, session)
        if not existing_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"message": "Task not found"},
            )

        effective_name = task.name if task.name is not None else existing_task.name
        effective_due_date = (
            task.due_date if task.due_date is not None else existing_task.due_date
        )
        if task.due_date is not None:
            validate_due_date(task.due_date)
        await check_task_uniqueness(
            effective_name, effective_due_date, session, task_id
        )
        updated_task = await update_task_partialy_repo(task_id, task, session)
        return updated_task
    except InvalidDueDateError as ide:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"message": str(ide)},
        ) from ide
    except DuplicateTaskError as dte:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": str(dte)},
        ) from dte


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, session: AsyncSession = Depends(get_session)):
    task = await get_task_by_id(task_id, session)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Task not found"},
        )

    await delete_task_repo(task_id, session)
