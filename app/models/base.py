"""
Clase base de SQLAlchemy con campos comunes para todos los modelos.
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Clase base declarativa de SQLAlchemy.
    Todos los modelos deben heredar de esta clase.
    Incluye campos de auditoría (created_at, updated_at) automáticos.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Fecha y hora de creación del registro",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Fecha y hora de la última actualización",
    )
