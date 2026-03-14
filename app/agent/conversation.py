"""
Gestión del historial de conversaciones por número de teléfono.
Mantiene el contexto en memoria con límite de mensajes por sesión.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.llm.provider import LLMMessage

logger = logging.getLogger(__name__)

# Configuración del historial
MAX_MESSAGES_PER_CONVERSATION = 20  # Mensajes máximos por sesión
SESSION_TIMEOUT_MINUTES = 60         # Minutos de inactividad antes de limpiar


@dataclass
class ConversationSession:
    """Sesión de conversación de un usuario."""
    phone_number: str
    contact_name: str
    messages: list[LLMMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

    def add_message(self, role: str, content: str) -> None:
        """Agrega un mensaje al historial y actualiza la actividad."""
        self.messages.append(LLMMessage(role=role, content=content))
        self.last_activity = datetime.now()

        # Mantener solo los últimos N mensajes (no se elimina el system prompt)
        user_assistant_messages = [
            m for m in self.messages if m.role in ("user", "assistant")
        ]
        if len(user_assistant_messages) > MAX_MESSAGES_PER_CONVERSATION:
            # Eliminar los mensajes más antiguos (manteniendo system)
            system_messages = [m for m in self.messages if m.role == "system"]
            recent_messages = user_assistant_messages[-MAX_MESSAGES_PER_CONVERSATION:]
            self.messages = system_messages + recent_messages

    def is_expired(self) -> bool:
        """Verifica si la sesión ha expirado por inactividad."""
        timeout = timedelta(minutes=SESSION_TIMEOUT_MINUTES)
        return datetime.now() - self.last_activity > timeout

    def get_messages_for_llm(self) -> list[LLMMessage]:
        """Retorna los mensajes formateados para enviar al LLM."""
        return self.messages.copy()

    @property
    def message_count(self) -> int:
        """Número de mensajes usuario/asistente en la sesión."""
        return sum(1 for m in self.messages if m.role in ("user", "assistant"))


class ConversationManager:
    """
    Gestor de sesiones de conversación en memoria.
    Una instancia global maneja todas las conversaciones activas.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, ConversationSession] = {}
        logger.info("ConversationManager inicializado")

    def get_or_create_session(
        self, phone_number: str, contact_name: str
    ) -> ConversationSession:
        """
        Obtiene la sesión existente o crea una nueva.
        Las sesiones expiradas se reinician automáticamente.

        Args:
            phone_number: Número de teléfono del usuario
            contact_name: Nombre del contacto de WhatsApp

        Returns:
            Sesión de conversación activa
        """
        existing = self._sessions.get(phone_number)

        if existing and not existing.is_expired():
            existing.contact_name = contact_name  # Actualizar nombre si cambió
            return existing

        # Crear nueva sesión (o reiniciar si expiró)
        if existing:
            logger.info(
                f"Sesión expirada para {phone_number}. Iniciando nueva sesión."
            )

        session = ConversationSession(
            phone_number=phone_number,
            contact_name=contact_name,
        )
        self._sessions[phone_number] = session
        logger.info(f"Nueva sesión de conversación para {phone_number} ({contact_name})")
        return session

    def clear_session(self, phone_number: str) -> None:
        """Elimina la sesión de un usuario."""
        if phone_number in self._sessions:
            del self._sessions[phone_number]
            logger.info(f"Sesión eliminada para {phone_number}")

    def cleanup_expired_sessions(self) -> int:
        """
        Elimina todas las sesiones expiradas.
        Retorna el número de sesiones eliminadas.
        """
        expired = [
            phone for phone, session in self._sessions.items()
            if session.is_expired()
        ]
        for phone in expired:
            del self._sessions[phone]

        if expired:
            logger.info(f"Se eliminaron {len(expired)} sesiones expiradas")
        return len(expired)

    @property
    def active_sessions(self) -> int:
        """Número de sesiones activas (no expiradas)."""
        return sum(
            1 for s in self._sessions.values() if not s.is_expired()
        )


# Instancia global del gestor de conversaciones
conversation_manager = ConversationManager()
