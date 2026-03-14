"""
Interfaz abstracta de proveedor LLM y fábrica de instancias.
Define el contrato que deben cumplir todos los proveedores.
"""

import logging
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMMessage(object):
    """Representa un mensaje en la conversación."""

    def __init__(self, role: str, content: str) -> None:
        self.role = role      # "system", "user", "assistant"
        self.content = content

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


class LLMResponse(object):
    """Respuesta normalizada de cualquier proveedor LLM."""

    def __init__(
        self,
        content: str,
        model: str,
        provider: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        raw_response: Any = None,
    ) -> None:
        self.content = content
        self.model = model
        self.provider = provider
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.raw_response = raw_response
        self.total_tokens = input_tokens + output_tokens

    def __str__(self) -> str:
        return self.content


class BaseLLMProvider(ABC):
    """
    Clase base abstracta para todos los proveedores LLM.
    Cualquier nuevo proveedor debe heredar de esta clase e implementar
    los métodos abstractos.
    """

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Nombre del proveedor (ej: 'gemini', 'openai', 'groq')."""
        ...

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """
        Genera una respuesta basada en el historial de mensajes.

        Args:
            messages: Lista de mensajes de la conversación
            temperature: Creatividad (0.0 = determinista, 1.0 = creativo)
            max_tokens: Número máximo de tokens en la respuesta

        Returns:
            LLMResponse con el contenido generado
        """
        ...

    async def generate_simple(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        """
        Método conveniente para generación simple con system + user message.

        Args:
            system_prompt: Instrucciones del sistema
            user_message: Mensaje del usuario
            temperature: Creatividad de la respuesta
            max_tokens: Tokens máximos en la respuesta

        Returns:
            Texto de la respuesta
        """
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_message),
        ]
        response = await self.generate(messages, temperature, max_tokens)
        return response.content


# ── Fábrica de proveedores ────────────────────────────────────────────────────

@lru_cache
def get_llm_provider() -> BaseLLMProvider:
    """
    Fábrica que crea el proveedor LLM según la configuración.
    La instancia se cachea para reutilizarla.

    Returns:
        Instancia del proveedor LLM configurado

    Raises:
        ValueError: Si el proveedor no es reconocido o falta API key
    """
    settings = get_settings()
    provider_name = settings.llm_provider
    api_key = settings.active_llm_api_key
    model = settings.active_llm_model

    if not api_key:
        raise ValueError(
            f"Falta el API key para el proveedor '{provider_name}'. "
            f"Configura la variable de entorno correspondiente en .env"
        )

    logger.info(f"Inicializando proveedor LLM: {provider_name} | Modelo: {model}")

    if provider_name == "gemini":
        from app.llm.gemini import GeminiProvider
        return GeminiProvider(api_key=api_key, model=model)

    elif provider_name == "openai":
        from app.llm.openai_provider import OpenAIProvider
        return OpenAIProvider(api_key=api_key, model=model)

    elif provider_name == "groq":
        from app.llm.groq_provider import GroqProvider
        return GroqProvider(api_key=api_key, model=model)

    else:
        raise ValueError(
            f"Proveedor LLM desconocido: '{provider_name}'. "
            f"Opciones válidas: gemini, openai, groq"
        )
