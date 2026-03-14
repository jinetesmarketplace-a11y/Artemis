"""
Configuración de la base de datos con SQLAlchemy async.
Proporciona el motor, la sesión y utilidades de acceso a datos.
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# ── Motor async ───────────────────────────────────────────────────────────────
def _create_engine() -> AsyncEngine:
    """Crea el motor de base de datos con la configuración apropiada."""
    engine_kwargs: dict = {
        "echo": settings.is_development,  # Mostrar SQL en desarrollo
        "pool_pre_ping": True,            # Verificar conexión antes de usar
    }

    # En testing usar NullPool para evitar problemas con conexiones
    if settings.app_env == "testing":
        engine_kwargs["poolclass"] = NullPool

    return create_async_engine(settings.database_url, **engine_kwargs)


engine: AsyncEngine = _create_engine()

# ── Fábrica de sesiones ───────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


# ── Dependencia de FastAPI ────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependencia de FastAPI para obtener una sesión de base de datos.
    Cierra la sesión automáticamente al finalizar el request.

    Uso:
        @router.get("/ejemplo")
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Context manager para uso fuera de FastAPI ─────────────────────────────────
@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager para obtener una sesión en scripts y tareas background.

    Uso:
        async with get_db_session() as db:
            resultado = await db.execute(...)
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Inicialización ────────────────────────────────────────────────────────────
async def init_db() -> None:
    """
    Inicializa la base de datos creando todas las tablas.
    En producción se prefiere usar migraciones de Alembic.
    Solo para desarrollo y testing.
    """
    from app.models.base import Base  # Importación lazy para evitar ciclos

    logger.info("Inicializando base de datos...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Base de datos inicializada correctamente.")


async def close_db() -> None:
    """Cierra el motor de base de datos y libera las conexiones."""
    logger.info("Cerrando conexiones de base de datos...")
    await engine.dispose()
    logger.info("Conexiones de base de datos cerradas.")
