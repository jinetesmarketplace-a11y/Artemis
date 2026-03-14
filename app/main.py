"""
Punto de entrada principal de Rivera Assistant.
Configura la aplicación FastAPI, ciclo de vida y routers.
"""

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db, close_db

# Configurar logging antes de cualquier otra importación
settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


# ── Ciclo de vida de la aplicación ────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Maneja el inicio y cierre de la aplicación.
    Se ejecuta automáticamente con FastAPI.
    """
    # ── Inicio ──────────────────────────────────────────
    logger.info("=" * 50)
    logger.info("Iniciando Rivera Assistant v0.1.0")
    logger.info(f"Entorno: {settings.app_env}")
    logger.info(f"Proveedor LLM: {settings.llm_provider}")
    logger.info("=" * 50)

    # Inicializar base de datos en desarrollo
    if settings.is_development:
        await init_db()

    yield  # La aplicación está corriendo aquí

    # ── Cierre ──────────────────────────────────────────
    logger.info("Cerrando Rivera Assistant...")
    await close_db()
    logger.info("Rivera Assistant cerrado correctamente.")


# ── Crear aplicación FastAPI ──────────────────────────────────────────────────
app = FastAPI(
    title="Rivera Assistant API",
    description=(
        "Asistente de IA para WhatsApp - Distribución de alimentos "
        "en el mercado de Pereira, Colombia (Mercasa)"
    ),
    version="0.1.0",
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    lifespan=lifespan,
)

# ── Middleware CORS ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.is_development else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Registrar routers ─────────────────────────────────────────────────────────
from app.whatsapp.webhook import router as whatsapp_router  # noqa: E402

app.include_router(
    whatsapp_router,
    prefix="/webhook",
    tags=["WhatsApp Webhook"],
)


# ── Endpoints de salud ────────────────────────────────────────────────────────
@app.get("/", tags=["Sistema"])
async def root() -> dict:
    """Endpoint raíz para verificar que la aplicación está corriendo."""
    return {
        "servicio": "Rivera Assistant",
        "version": "0.1.0",
        "estado": "activo",
        "proveedor_llm": settings.llm_provider,
    }


@app.get("/health", tags=["Sistema"])
async def health_check() -> dict:
    """Health check para monitoreo y Docker healthcheck."""
    return {
        "estado": "saludable",
        "entorno": settings.app_env,
    }
