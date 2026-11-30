import asyncio
import os
from logging.config import fileConfig

from dotenv import load_dotenv
from sqlalchemy import URL, make_url, pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

import src.task_mgmt_api.model  # noqa: F401
from alembic import context
from src.task_mgmt_api.database import Base

# Automatically import all modules in the model package to ensure all models
# are registered

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if database_url:
    # make_url turns an address string into a URL object, which is easier to manipulate
    DATABASE_URL = make_url(database_url)
    if DATABASE_URL.drivername == "postgresql":
        # Use the asyncpg driver for PostgreSQL
        DATABASE_URL = DATABASE_URL.set(drivername="postgresql+asyncpg")
    query_params = dict(DATABASE_URL.query)
    if "sslmode" in query_params:
        query_params["ssl"] = query_params.pop("sslmode")
    query_params.pop("channel_binding", None)
    DATABASE_URL = DATABASE_URL.set(query=query_params)

else:
    drivername = os.getenv("DB_DRIVER")
    username = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    db = os.getenv("DB_NAME")

    DATABASE_URL = URL.create(
        drivername=drivername,
        username=username,
        password=password,
        host=host,
        port=port,
        database=db,
        query={"ssl": "require"} if os.getenv("DB_SSLMODE") == "require" else {},
    )


# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config
config.set_main_option(
    "sqlalchemy.url",
    DATABASE_URL.render_as_string(hide_password=False).replace("%", "%%"),
)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.

    """

    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
