"""
Servicio de calendario interno.
Gestiona eventos de entregas, citas y recordatorios de Rivera.
"""

import logging
from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calendar import CalendarEvent

logger = logging.getLogger(__name__)


class CalendarService:
    """Servicio para operaciones del calendario."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_events(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        client_id: int | None = None,
        event_type: str | None = None,
    ) -> list[CalendarEvent]:
        """
        Obtiene eventos del calendario con filtros opcionales.

        Args:
            start_date: Fecha de inicio del rango (default: hoy)
            end_date: Fecha de fin del rango (default: 7 días después)
            client_id: Filtrar por cliente
            event_type: Filtrar por tipo de evento

        Returns:
            Lista de eventos ordenados por fecha y hora
        """
        if start_date is None:
            start_date = date.today()
        if end_date is None:
            end_date = start_date + timedelta(days=7)

        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.event_date >= start_date,
                CalendarEvent.event_date <= end_date,
            )
            .order_by(CalendarEvent.event_date, CalendarEvent.event_time)
        )

        if client_id:
            stmt = stmt.where(CalendarEvent.client_id == client_id)

        if event_type:
            stmt = stmt.where(CalendarEvent.event_type == event_type)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_event(
        self,
        title: str,
        event_date: date,
        event_time: time | None = None,
        description: str | None = None,
        event_type: str = "general",
        client_id: int | None = None,
        location: str | None = None,
        whatsapp_message_id: str | None = None,
    ) -> CalendarEvent:
        """
        Crea un nuevo evento en el calendario.

        Args:
            title: Título del evento
            event_date: Fecha del evento
            event_time: Hora del evento (None = todo el día)
            description: Descripción del evento
            event_type: Tipo: entrega, cobro, cita, recordatorio, general
            client_id: ID del cliente relacionado
            location: Lugar del evento
            whatsapp_message_id: ID del mensaje de WhatsApp origen

        Returns:
            Evento creado
        """
        event = CalendarEvent(
            title=title,
            event_date=event_date,
            event_time=event_time,
            description=description,
            event_type=event_type,
            client_id=client_id,
            location=location,
            whatsapp_message_id=whatsapp_message_id,
        )
        self.db.add(event)
        await self.db.flush()

        time_str = event_time.strftime("%H:%M") if event_time else "todo el día"
        logger.info(
            f"Evento creado: '{title}' | Fecha: {event_date} {time_str}"
        )
        return event

    async def mark_completed(self, event_id: int) -> CalendarEvent | None:
        """
        Marca un evento como completado.

        Args:
            event_id: ID del evento

        Returns:
            Evento actualizado o None si no existe
        """
        event = await self.db.get(CalendarEvent, event_id)
        if not event:
            return None

        event.is_completed = True
        await self.db.flush()
        logger.info(f"Evento #{event_id} marcado como completado")
        return event

    async def get_daily_summary(self, summary_date: date | None = None) -> dict:
        """
        Genera un resumen de los eventos del día.

        Args:
            summary_date: Fecha del resumen (default: hoy)

        Returns:
            Diccionario con el resumen del día
        """
        if summary_date is None:
            summary_date = date.today()

        events = await self.get_events(
            start_date=summary_date,
            end_date=summary_date,
        )

        pending = [e for e in events if not e.is_completed]
        completed = [e for e in events if e.is_completed]

        return {
            "fecha": summary_date.isoformat(),
            "total_eventos": len(events),
            "pendientes": len(pending),
            "completados": len(completed),
            "eventos": [
                {
                    "id": e.id,
                    "titulo": e.title,
                    "hora": e.event_time.strftime("%H:%M") if e.event_time else "Todo el día",
                    "tipo": e.event_type,
                    "completado": e.is_completed,
                }
                for e in events
            ],
        }
