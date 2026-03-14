"""
Modelo de eventos del calendario interno.
Gestiona entregas programadas, citas y recordatorios.
"""

from datetime import date, time
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class CalendarEvent(Base):
    """
    Evento del calendario de Rivera.
    Puede ser una entrega, cita con cliente, pago, o recordatorio.
    """
    __tablename__ = "calendar_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        doc="Título del evento",
    )
    event_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        doc="Fecha del evento",
    )
    event_time: Mapped[time | None] = mapped_column(
        Time,
        nullable=True,
        doc="Hora del evento (None = todo el día)",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Descripción o notas del evento",
    )
    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="general",
        doc="Tipo: entrega, cobro, cita, recordatorio, general",
    )
    client_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Cliente relacionado con el evento (opcional)",
    )
    is_completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        doc="Indica si el evento ha sido completado",
    )
    location: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
        doc="Lugar del evento (dirección en Pereira)",
    )
    whatsapp_message_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="ID del mensaje de WhatsApp que creó el evento",
    )

    # Relaciones
    client: Mapped["User | None"] = relationship(
        "User",
        back_populates="calendar_events",
        lazy="selectin",
    )

    @property
    def formatted_datetime(self) -> str:
        """Fecha y hora formateada en español."""
        date_str = self.event_date.strftime("%d/%m/%Y")
        if self.event_time:
            time_str = self.event_time.strftime("%H:%M")
            return f"{date_str} a las {time_str}"
        return f"{date_str} (todo el día)"

    def __repr__(self) -> str:
        return (
            f"<CalendarEvent id={self.id} title={self.title} "
            f"date={self.event_date}>"
        )
