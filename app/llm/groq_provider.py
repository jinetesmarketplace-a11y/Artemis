"""
Implementación del proveedor LLM usando Groq.
Groq ofrece inferencia ultrarrápida, ideal para chatbots en tiempo real.
"""

import logging

from groq import AsyncGroq

from app.llm.provider import BaseLLMProvider, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)


class GroqProvider(BaseLLMProvider):
    """
    Proveedor LLM de Groq.
    Modelos disponibles: llama-3.1-8b-instant, llama-3.1-70b-versatile,
    mixtral-8x7b-32768, gemma2-9b-it.
    """

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant") -> None:
        super().__init__(api_key=api_key, model=model)
        self._client = AsyncGroq(api_key=api_key)
        logger.info(f"Proveedor Groq inicializado | Modelo: {model}")

    @property
    def provider_name(self) -> str:
        return "groq"

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """
        Genera una respuesta usando la API de Groq.
        Compatible con el formato de mensajes de OpenAI.
        """
        groq_messages = [msg.to_dict() for msg in messages]

        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=groq_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            content = response.choices[0].message.content or ""
            input_tokens = response.usage.prompt_tokens if response.usage else 0
            output_tokens = response.usage.completion_tokens if response.usage else 0

            return LLMResponse(
                content=content,
                model=self.model,
                provider=self.provider_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                raw_response=response,
            )

        except Exception as e:
            logger.error(f"Error en Groq generate: {e}", exc_info=True)
            raise RuntimeError(f"Error al generar respuesta con Groq: {e}") from e
