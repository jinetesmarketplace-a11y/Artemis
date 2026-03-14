"""
Entorno de Alembic para migraciones de base de datos.
Configurado para usar SQLAlchemy async con asyncpg.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Importar configuración de la aplicación
from app.config import get_settings

# Importar todos los modelos para que Alembic los detecte
from app.models.base import Base
from app.models.user import User          # noqa: F401
from app.models.product import Product    # noqa: F401
from app.models.order import Order, OrderItem  # noqa: F401
from app.models.invoice import Invoice    # noqa: F401
from app.models.calendar import CalendarEvent  # noqa: F401

# Objeto de configuración de Alembic (lee alembic.ini)
config = context.config

# Configurar logging desde alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadatos del modelo para 'autogenerate'
target_metadata = Base.metadata

# Sobrescribir la URL desde las variables de entorno
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)


def run_migrations_offline() -> None:
    """
    Ejecuta las migraciones en modo 'offline'.
    No requiere conexión a la base de datos, genera el SQL.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Ejecuta las migraciones en una conexión dada."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Ejecuta las migraciones en modo 'online' de forma asíncrona.
    Requiere una conexión real a la base de datos.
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
    """Punto de entrada para migraciones en modo online."""
    asyncio.run(run_async_migrations())


# ── Ejecutar según el modo ─────────────────────────────────────────────────────
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
