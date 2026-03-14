"""
Configuración centralizada de la aplicación.
Lee todas las variables desde el archivo .env usando pydantic-settings.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Configuración principal de Rivera Assistant.
    Todas las variables se cargan desde el archivo .env.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── WhatsApp Cloud API ─────────────────────────────────────────────────────
    whatsapp_token: str = Field(
        description="Token de acceso de la app de Meta for Developers"
    )
    whatsapp_phone_number_id: str = Field(
        description="ID del número de teléfono de WhatsApp Business"
    )
    whatsapp_verify_token: str = Field(
        description="Token secreto para verificar el webhook de WhatsApp"
    )

    # ── Proveedor LLM ─────────────────────────────────────────────────────────
    llm_provider: Literal["gemini", "openai", "groq"] = Field(
        default="gemini",
        description="Proveedor LLM activo: gemini, openai o groq",
    )

    # Gemini
    gemini_api_key: str = Field(default="", description="API key de Google Gemini")
    gemini_model: str = Field(
        default="gemini-1.5-flash", description="Modelo de Gemini a utilizar"
    )

    # OpenAI
    openai_api_key: str = Field(default="", description="API key de OpenAI")
    openai_model: str = Field(
        default="gpt-4o-mini", description="Modelo de OpenAI a utilizar"
    )

    # Groq
    groq_api_key: str = Field(default="", description="API key de Groq")
    groq_model: str = Field(
        default="llama-3.1-8b-instant", description="Modelo de Groq a utilizar"
    )

    # ── Base de datos ──────────────────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://rivera:rivera_secret@postgres:5432/rivera_db",
        description="URL de conexión async a PostgreSQL",
    )

    # ── Rivera ────────────────────────────────────────────────────────────────
    rivera_phone: str = Field(
        description="Número de teléfono de Rivera (formato: 573XXXXXXXXX)"
    )
    assistant_name: str = Field(
        default="Rivera Assistant",
        description="Nombre del asistente en los mensajes",
    )

    # ── Aplicación ────────────────────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = Field(
        default="development", description="Entorno de ejecución"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", description="Nivel de logs"
    )
    app_port: int = Field(default=8000, description="Puerto de la aplicación")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Valida que la URL de base de datos use el driver async."""
        if not v.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "DATABASE_URL debe usar el driver asyncpg: "
                "postgresql+asyncpg://usuario:password@host:puerto/db"
            )
        return v

    @property
    def is_development(self) -> bool:
        """Retorna True si el entorno es de desarrollo."""
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        """Retorna True si el entorno es de producción."""
        return self.app_env == "production"

    @property
    def active_llm_api_key(self) -> str:
        """Retorna el API key del proveedor LLM activo."""
        keys = {
            "gemini": self.gemini_api_key,
            "openai": self.openai_api_key,
            "groq": self.groq_api_key,
        }
        return keys.get(self.llm_provider, "")

    @property
    def active_llm_model(self) -> str:
        """Retorna el modelo del proveedor LLM activo."""
        models = {
            "gemini": self.gemini_model,
            "openai": self.openai_model,
            "groq": self.groq_model,
        }
        return models.get(self.llm_provider, "")


@lru_cache
def get_settings() -> Settings:
    """
    Crea y cachea la instancia de configuración.
    Usar esta función en lugar de instanciar Settings directamente.

    Ejemplo:
        from app.config import get_settings
        settings = get_settings()
    """
    return Settings()
