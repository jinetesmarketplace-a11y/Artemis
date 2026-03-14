"""
Implementación del proveedor LLM usando Google Gemini.
Utiliza la biblioteca google-generativeai.
"""

import logging

import google.generativeai as genai
from google.generativeai.types import GenerationConfig

from app.llm.provider import BaseLLMProvider, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)


class GeminiProvider(BaseLLMProvider):
    """
    Proveedor LLM de Google Gemini.
    Soporta los modelos gemini-1.5-flash y gemini-1.5-pro.
    """

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash") -> None:
        super().__init__(api_key=api_key, model=model)
        genai.configure(api_key=api_key)
        self._client = genai.GenerativeModel(model_name=model)
        logger.info(f"Proveedor Gemini inicializado | Modelo: {model}")

    @property
    def provider_name(self) -> str:
        return "gemini"

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """
        Genera una respuesta usando Google Gemini.
        Convierte el formato de mensajes al formato de Gemini.
        """
        # Separar el system prompt de los mensajes de conversación
        system_instruction = None
        chat_messages = []

        for msg in messages:
            if msg.role == "system":
                system_instruction = msg.content
            elif msg.role == "user":
                chat_messages.append({"role": "user", "parts": [msg.content]})
            elif msg.role == "assistant":
                chat_messages.append({"role": "model", "parts": [msg.content]})

        # Crear el modelo con instrucción de sistema si existe
        if system_instruction:
            model = genai.GenerativeModel(
                model_name=self.model,
                system_instruction=system_instruction,
            )
        else:
            model = self._client

        generation_config = GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        try:
            # Si hay historial de conversación, usar chat
            if len(chat_messages) > 1:
                chat = model.start_chat(history=chat_messages[:-1])
                last_message = chat_messages[-1]["parts"][0]
                response = await chat.send_message_async(
                    last_message,
                    generation_config=generation_config,
                )
            else:
                # Mensaje único
                user_text = chat_messages[0]["parts"][0] if chat_messages else ""
                response = await model.generate_content_async(
                    user_text,
                    generation_config=generation_config,
                )

            # Extraer tokens de uso si están disponibles
            input_tokens = 0
            output_tokens = 0
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                input_tokens = response.usage_metadata.prompt_token_count or 0
                output_tokens = response.usage_metadata.candidates_token_count or 0

            return LLMResponse(
                content=response.text,
                model=self.model,
                provider=self.provider_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                raw_response=response,
            )

        except Exception as e:
            logger.error(f"Error en Gemini generate: {e}", exc_info=True)
            raise RuntimeError(f"Error al generar respuesta con Gemini: {e}") from e
