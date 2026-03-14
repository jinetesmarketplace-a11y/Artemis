"""
Implementación del proveedor LLM usando OpenAI.
Soporta GPT-4o, GPT-4o-mini y otros modelos compatibles.
"""

import logging

from openai import AsyncOpenAI

from app.llm.provider import BaseLLMProvider, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """
    Proveedor LLM de OpenAI.
    Compatible con GPT-4o, GPT-4o-mini, GPT-3.5-turbo.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        super().__init__(api_key=api_key, model=model)
        self._client = AsyncOpenAI(api_key=api_key)
        logger.info(f"Proveedor OpenAI inicializado | Modelo: {model}")

    @property
    def provider_name(self) -> str:
        return "openai"

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """
        Genera una respuesta usando la API de OpenAI.
        El formato de mensajes es nativo de OpenAI.
        """
        openai_messages = [msg.to_dict() for msg in messages]

        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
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
            logger.error(f"Error en OpenAI generate: {e}", exc_info=True)
            raise RuntimeError(f"Error al generar respuesta con OpenAI: {e}") from e
