"""
Módulo para enviar mensajes de WhatsApp a través de la Cloud API de Meta.
Implementa los tipos de mensaje más comunes para el asistente.
"""

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# URL base de la API de WhatsApp Cloud
WHATSAPP_API_URL = (
    f"https://graph.facebook.com/v20.0/"
    f"{settings.whatsapp_phone_number_id}/messages"
)

HEADERS = {
    "Authorization": f"Bearer {settings.whatsapp_token}",
    "Content-Type": "application/json",
}


async def _send_request(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Envía una solicitud a la API de WhatsApp Cloud.
    Retorna la respuesta JSON o lanza excepción en caso de error.
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            WHATSAPP_API_URL,
            headers=HEADERS,
            json=payload,
        )
        response.raise_for_status()
        return response.json()


async def send_text_message(to: str, message: str) -> dict[str, Any]:
    """
    Envía un mensaje de texto simple.

    Args:
        to: Número de teléfono destino (formato: 573XXXXXXXXX)
        message: Texto del mensaje (máximo 4096 caracteres)

    Returns:
        Respuesta de la API de WhatsApp
    """
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message,
        },
    }

    logger.debug(f"Enviando mensaje de texto a {to}: {message[:50]}...")
    result = await _send_request(payload)
    logger.info(f"Mensaje enviado a {to} | ID: {result.get('messages', [{}])[0].get('id', 'N/A')}")
    return result


async def send_template_message(
    to: str,
    template_name: str,
    language_code: str = "es",
    components: list[dict] | None = None,
) -> dict[str, Any]:
    """
    Envía un mensaje de plantilla (template) aprobado por Meta.

    Args:
        to: Número de teléfono destino
        template_name: Nombre de la plantilla aprobada en Meta
        language_code: Código de idioma (ej: "es", "en_US")
        components: Componentes dinámicos de la plantilla

    Returns:
        Respuesta de la API de WhatsApp
    """
    payload: dict[str, Any] = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language_code},
        },
    }

    if components:
        payload["template"]["components"] = components

    logger.debug(f"Enviando plantilla '{template_name}' a {to}")
    return await _send_request(payload)


async def send_interactive_buttons(
    to: str,
    body_text: str,
    buttons: list[dict[str, str]],
    header_text: str | None = None,
    footer_text: str | None = None,
) -> dict[str, Any]:
    """
    Envía un mensaje con botones interactivos (máximo 3 botones).

    Args:
        to: Número de teléfono destino
        body_text: Texto principal del mensaje
        buttons: Lista de botones [{"id": "...", "title": "..."}]
        header_text: Texto opcional del encabezado
        footer_text: Texto opcional del pie de página

    Returns:
        Respuesta de la API de WhatsApp
    """
    interactive: dict[str, Any] = {
        "type": "button",
        "body": {"text": body_text},
        "action": {
            "buttons": [
                {
                    "type": "reply",
                    "reply": {"id": btn["id"], "title": btn["title"]},
                }
                for btn in buttons[:3]  # Máximo 3 botones
            ]
        },
    }

    if header_text:
        interactive["header"] = {"type": "text", "text": header_text}
    if footer_text:
        interactive["footer"] = {"text": footer_text}

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": interactive,
    }

    logger.debug(f"Enviando botones interactivos a {to}")
    return await _send_request(payload)


async def send_interactive_list(
    to: str,
    body_text: str,
    button_text: str,
    sections: list[dict[str, Any]],
    header_text: str | None = None,
    footer_text: str | None = None,
) -> dict[str, Any]:
    """
    Envía un mensaje con lista de opciones interactiva.

    Args:
        to: Número de teléfono destino
        body_text: Texto principal del mensaje
        button_text: Texto del botón que abre la lista
        sections: Secciones con sus items
        header_text: Texto opcional del encabezado
        footer_text: Texto opcional del pie de página

    Returns:
        Respuesta de la API de WhatsApp
    """
    interactive: dict[str, Any] = {
        "type": "list",
        "body": {"text": body_text},
        "action": {
            "button": button_text,
            "sections": sections,
        },
    }

    if header_text:
        interactive["header"] = {"type": "text", "text": header_text}
    if footer_text:
        interactive["footer"] = {"text": footer_text}

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": interactive,
    }

    logger.debug(f"Enviando lista interactiva a {to}")
    return await _send_request(payload)


async def send_document(
    to: str,
    document_url: str,
    filename: str,
    caption: str | None = None,
) -> dict[str, Any]:
    """
    Envía un documento (PDF, Excel, etc.) por URL.

    Args:
        to: Número de teléfono destino
        document_url: URL pública del documento
        filename: Nombre del archivo que verá el usuario
        caption: Descripción opcional del documento

    Returns:
        Respuesta de la API de WhatsApp
    """
    document_data: dict[str, Any] = {
        "link": document_url,
        "filename": filename,
    }

    if caption:
        document_data["caption"] = caption

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "document",
        "document": document_data,
    }

    logger.debug(f"Enviando documento '{filename}' a {to}")
    return await _send_request(payload)


async def mark_message_as_read(message_id: str) -> dict[str, Any]:
    """
    Marca un mensaje como leído (muestra las dos palomitas azules).

    Args:
        message_id: ID del mensaje a marcar como leído

    Returns:
        Respuesta de la API de WhatsApp
    """
    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    }

    return await _send_request(payload)
