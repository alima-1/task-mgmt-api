from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from task_mgmt_api.exceptions import DuplicateTaskError, InvalidDueDateError
from task_mgmt_api.repository.task import get_task_by_name_and_due_date


async def check_task_uniqueness(
    name: str,
    due_date: date,
    session: AsyncSession,
    exclude_task_id: int | None = None,
) -> None:
    if name is None or due_date is None:
        return
    existing_task = await get_task_by_name_and_due_date(name, due_date, session)
    if existing_task is not None and (
        exclude_task_id is None or existing_task.id != exclude_task_id
    ):
        raise DuplicateTaskError("Task with the same name and due date already exists")


def validate_due_date(due_date: date | None) -> None:
    if due_date is not None and due_date < date.today():
        raise InvalidDueDateError("Due date cannot be in the past")
