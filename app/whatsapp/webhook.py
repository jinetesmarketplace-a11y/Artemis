"""
Router de FastAPI para el webhook de WhatsApp Cloud API.
Maneja la verificación inicial y la recepción de mensajes entrantes.
"""

import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.whatsapp.models import WhatsAppWebhookPayload
from app.whatsapp.sender import mark_message_as_read

logger = logging.getLogger(__name__)

router = APIRouter()
settings = get_settings()


# ── Verificación del webhook ──────────────────────────────────────────────────

@router.get(
    "/whatsapp",
    response_class=PlainTextResponse,
    summary="Verificar webhook de WhatsApp",
    description=(
        "Meta llama a este endpoint para verificar que el webhook es válido. "
        "Responde con el challenge si el token de verificación coincide."
    ),
)
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> str:
    """
    Verificación del webhook de WhatsApp (GET).
    Meta envía esta solicitud para confirmar que el servidor es válido.
    """
    logger.info(f"Solicitud de verificación de webhook | Mode: {hub_mode}")

    if hub_mode != "subscribe":
        logger.warning(f"Modo de verificación inválido: {hub_mode}")
        raise HTTPException(status_code=403, detail="Modo inválido")

    if hub_verify_token != settings.whatsapp_verify_token:
        logger.warning("Token de verificación incorrecto")
        raise HTTPException(status_code=403, detail="Token de verificación incorrecto")

    logger.info("Webhook verificado correctamente")
    return hub_challenge


# ── Recepción de mensajes ─────────────────────────────────────────────────────

@router.post(
    "/whatsapp",
    summary="Recibir mensajes de WhatsApp",
    description="Recibe notificaciones de mensajes entrantes y eventos de estado.",
)
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict:
    """
    Recepción de eventos del webhook de WhatsApp (POST).
    Procesa mensajes entrantes de forma asíncrona en background.
    """
    try:
        raw_body = await request.json()
    except Exception as e:
        logger.error(f"Error al parsear el body del webhook: {e}")
        raise HTTPException(status_code=400, detail="Payload inválido")

    # Responder inmediatamente con 200 para evitar reintentos de Meta
    # El procesamiento real ocurre en background
    try:
        payload = WhatsAppWebhookPayload(**raw_body)
    except Exception as e:
        logger.error(f"Error al parsear el payload de WhatsApp: {e}")
        # Retornar 200 de todas formas para que Meta no reintente
        return {"status": "error", "detail": str(e)}

    # Verificar que es un evento de WhatsApp
    if payload.object != "whatsapp_business_account":
        logger.warning(f"Objeto desconocido en webhook: {payload.object}")
        return {"status": "ignorado"}

    # Procesar mensajes en background para responder rápido a Meta
    messages = payload.get_messages()
    if messages:
        background_tasks.add_task(process_messages, messages)

    return {"status": "ok"}


async def process_messages(messages: list) -> None:
    """
    Procesa los mensajes recibidos en background.
    Llama al agente de IA para generar respuestas.
    """
    from app.agent.core import process_incoming_message

    for message, contact_name in messages:
        try:
            logger.info(
                f"Mensaje recibido | De: {message.phone_number} ({contact_name}) "
                f"| Tipo: {message.type}"
            )

            # Marcar como leído
            await mark_message_as_read(message.id)

            # Solo procesar mensajes de texto por ahora
            if message.type == "text" and message.text_content:
                await process_incoming_message(
                    phone_number=message.phone_number,
                    contact_name=contact_name,
                    message_text=message.text_content,
                    message_id=message.id,
                )
            elif message.type in ("image", "audio", "document"):
                # Notificar al usuario que no se procesan archivos aún
                from app.whatsapp.sender import send_text_message
                await send_text_message(
                    to=message.phone_number,
                    message=(
                        "Por el momento solo proceso mensajes de texto. "
                        "Por favor escríbeme tu consulta. 😊"
                    ),
                )

        except Exception as e:
            logger.error(
                f"Error procesando mensaje de {message.phone_number}: {e}",
                exc_info=True,
            )
