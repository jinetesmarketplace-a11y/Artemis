"""
Núcleo del agente de IA Rivera Assistant.
Procesa los mensajes entrantes, gestiona el contexto y genera respuestas.
"""

import logging

from app.agent.conversation import conversation_manager
from app.agent.prompts import SYSTEM_PROMPT
from app.config import get_settings
from app.llm.provider import LLMMessage, get_llm_provider
from app.whatsapp.sender import send_text_message

logger = logging.getLogger(__name__)

settings = get_settings()

# Palabras que reinician la conversación
RESET_KEYWORDS = {"reiniciar", "reset", "limpiar", "nueva conversación", "empezar de nuevo"}

# Comandos especiales del sistema
HELP_KEYWORDS = {"ayuda", "help", "menú", "menu", "opciones", "qué puedes hacer"}


async def process_incoming_message(
    phone_number: str,
    contact_name: str,
    message_text: str,
    message_id: str,
) -> None:
    """
    Procesa un mensaje de texto entrante de WhatsApp.
    Gestiona el contexto, llama al LLM y envía la respuesta.

    Args:
        phone_number: Número del remitente (ej: 573XXXXXXXXX)
        contact_name: Nombre del contacto en WhatsApp
        message_text: Texto del mensaje recibido
        message_id: ID del mensaje de WhatsApp
    """
    logger.info(
        f"Procesando mensaje | De: {phone_number} ({contact_name}) | "
        f"Texto: {message_text[:80]}..."
    )

    # ── Comandos especiales ──────────────────────────────────────────────────
    if message_text.strip().lower() in RESET_KEYWORDS:
        conversation_manager.clear_session(phone_number)
        await send_text_message(
            to=phone_number,
            message="Conversación reiniciada. ¡Hola de nuevo! ¿En qué te puedo ayudar? 😊",
        )
        return

    if message_text.strip().lower() in HELP_KEYWORDS:
        await send_help_message(phone_number)
        return

    # ── Obtener / crear sesión ────────────────────────────────────────────────
    session = conversation_manager.get_or_create_session(
        phone_number=phone_number,
        contact_name=contact_name,
    )

    # ── Inicializar con system prompt si es primera vez ───────────────────────
    if not session.messages:
        session.add_message(
            role="system",
            content=SYSTEM_PROMPT + f"\n\nNombre del contacto: {contact_name}\nTeléfono: {phone_number}",
        )

    # Agregar el mensaje del usuario al historial
    session.add_message(role="user", content=message_text)

    # ── Generar respuesta con el LLM ─────────────────────────────────────────
    try:
        llm = get_llm_provider()
        messages_for_llm = session.get_messages_for_llm()

        response = await llm.generate(
            messages=messages_for_llm,
            temperature=0.7,
            max_tokens=1024,
        )

        assistant_response = response.content

        # Agregar la respuesta del asistente al historial
        session.add_message(role="assistant", content=assistant_response)

        logger.info(
            f"Respuesta generada | Para: {phone_number} | "
            f"Tokens: {response.total_tokens} | "
            f"Longitud: {len(assistant_response)} chars"
        )

        # ── Enviar respuesta por WhatsApp ─────────────────────────────────────
        # Dividir mensajes largos si superan el límite de WhatsApp (4096 chars)
        if len(assistant_response) > 4096:
            chunks = _split_message(assistant_response)
            for chunk in chunks:
                await send_text_message(to=phone_number, message=chunk)
        else:
            await send_text_message(to=phone_number, message=assistant_response)

    except Exception as e:
        logger.error(
            f"Error generando respuesta para {phone_number}: {e}",
            exc_info=True,
        )
        await send_text_message(
            to=phone_number,
            message=(
                "Lo siento, tuve un problema procesando tu mensaje. "
                "Por favor intenta de nuevo en un momento. 🙏"
            ),
        )


async def send_help_message(phone_number: str) -> None:
    """Envía el menú de ayuda al usuario."""
    help_text = (
        "🤖 *Rivera Assistant* - ¿Qué puedo hacer por ti?\n\n"
        "📦 *Pedidos*\n"
        "• \"Hacer un pedido de...\"\n"
        "• \"Ver mis pedidos de hoy\"\n\n"
        "💰 *Precios y productos*\n"
        "• \"¿Cuánto cuesta el tomate?\"\n"
        "• \"Buscar productos de verduras\"\n\n"
        "📅 *Calendario*\n"
        "• \"Ver eventos de esta semana\"\n"
        "• \"Agendar entrega para el...\"\n\n"
        "🧾 *Facturas*\n"
        "• \"Generar factura del pedido #123\"\n\n"
        "📊 *Resumen*\n"
        "• \"Resumen del día\"\n\n"
        "_Escribe *reiniciar* para empezar de nuevo_"
    )
    await send_text_message(to=phone_number, message=help_text)


def _split_message(text: str, max_length: int = 4096) -> list[str]:
    """
    Divide un mensaje largo en partes respetando los saltos de línea.

    Args:
        text: Texto a dividir
        max_length: Longitud máxima de cada parte

    Returns:
        Lista de partes del mensaje
    """
    if len(text) <= max_length:
        return [text]

    parts = []
    current_part = ""

    for line in text.split("\n"):
        if len(current_part) + len(line) + 1 > max_length:
            if current_part:
                parts.append(current_part.strip())
            current_part = line
        else:
            current_part += ("\n" if current_part else "") + line

    if current_part:
        parts.append(current_part.strip())

    return parts
