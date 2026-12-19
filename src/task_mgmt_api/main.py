from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from task_mgmt_api.database import close_db, init_db
from task_mgmt_api.exception_handlers import (
    integrity_error_handler,
    sqlalchemy_error_handler,
)

from .router.tasks import router as tasks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
    await close_db()


app = FastAPI(title="Task Management API", version="1.0.0", lifespan=lifespan)


app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)

app.include_router(tasks_router)
