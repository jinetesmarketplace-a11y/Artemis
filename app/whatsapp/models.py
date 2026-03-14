"""
Modelos Pydantic para los payloads del webhook de WhatsApp Cloud API.
Basados en la documentación oficial de Meta:
https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks/payload-examples
"""

from typing import Any
from pydantic import BaseModel, Field


# ── Componentes de mensajes recibidos ────────────────────────────────────────

class WhatsAppTextMessage(BaseModel):
    """Cuerpo de un mensaje de texto."""
    body: str


class WhatsAppLocationMessage(BaseModel):
    """Datos de un mensaje de ubicación."""
    latitude: float
    longitude: float
    name: str | None = None
    address: str | None = None


class WhatsAppImageMessage(BaseModel):
    """Datos de un mensaje de imagen."""
    id: str
    mime_type: str
    sha256: str
    caption: str | None = None


class WhatsAppAudioMessage(BaseModel):
    """Datos de un mensaje de audio."""
    id: str
    mime_type: str
    sha256: str
    voice: bool = False


class WhatsAppDocumentMessage(BaseModel):
    """Datos de un mensaje de documento."""
    id: str
    mime_type: str
    sha256: str
    filename: str | None = None
    caption: str | None = None


class WhatsAppButtonReply(BaseModel):
    """Respuesta de botón interactivo."""
    id: str
    title: str


class WhatsAppListReply(BaseModel):
    """Respuesta de lista interactiva."""
    id: str
    title: str
    description: str | None = None


class WhatsAppInteractiveMessage(BaseModel):
    """Mensaje interactivo (botón o lista)."""
    type: str  # "button_reply" o "list_reply"
    button_reply: WhatsAppButtonReply | None = None
    list_reply: WhatsAppListReply | None = None


class WhatsAppMessage(BaseModel):
    """Mensaje recibido de WhatsApp."""
    id: str
    from_: str = Field(alias="from")
    timestamp: str
    type: str  # text, image, audio, document, location, interactive

    # Contenido según tipo
    text: WhatsAppTextMessage | None = None
    image: WhatsAppImageMessage | None = None
    audio: WhatsAppAudioMessage | None = None
    document: WhatsAppDocumentMessage | None = None
    location: WhatsAppLocationMessage | None = None
    interactive: WhatsAppInteractiveMessage | None = None

    model_config = {"populate_by_name": True}

    @property
    def phone_number(self) -> str:
        """Número de teléfono del remitente."""
        return self.from_

    @property
    def text_content(self) -> str | None:
        """Extrae el texto del mensaje, sea de tipo texto o interactivo."""
        if self.type == "text" and self.text:
            return self.text.body
        if self.type == "interactive" and self.interactive:
            if self.interactive.button_reply:
                return self.interactive.button_reply.title
            if self.interactive.list_reply:
                return self.interactive.list_reply.title
        return None


class WhatsAppProfile(BaseModel):
    """Perfil del contacto."""
    name: str


class WhatsAppContact(BaseModel):
    """Datos del contacto que envió el mensaje."""
    profile: WhatsAppProfile
    wa_id: str


class WhatsAppMetadata(BaseModel):
    """Metadatos del número de teléfono receptor."""
    display_phone_number: str
    phone_number_id: str


class WhatsAppValue(BaseModel):
    """Valor del evento del webhook."""
    messaging_product: str
    metadata: WhatsAppMetadata
    contacts: list[WhatsAppContact] | None = None
    messages: list[WhatsAppMessage] | None = None
    statuses: list[dict[str, Any]] | None = None


class WhatsAppChange(BaseModel):
    """Cambio reportado en el webhook."""
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    """Entrada del webhook."""
    id: str
    changes: list[WhatsAppChange]


class WhatsAppWebhookPayload(BaseModel):
    """
    Payload completo del webhook de WhatsApp Cloud API.
    Este es el objeto raíz que recibe el endpoint /webhook.
    """
    object: str
    entry: list[WhatsAppEntry]

    def get_messages(self) -> list[tuple[WhatsAppMessage, str]]:
        """
        Extrae todos los mensajes con el nombre del contacto.
        Retorna lista de tuplas (mensaje, nombre_contacto).
        """
        results = []
        for entry in self.entry:
            for change in entry.changes:
                if change.field != "messages":
                    continue
                value = change.value
                messages = value.messages or []
                contacts = value.contacts or []

                # Mapear wa_id → nombre
                name_map = {c.wa_id: c.profile.name for c in contacts}

                for msg in messages:
                    contact_name = name_map.get(msg.phone_number, msg.phone_number)
                    results.append((msg, contact_name))
        return results
