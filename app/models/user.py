"""
Modelo de usuario: Rivera (dueño) y sus clientes (restaurantes/tiendas).
"""

import enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.calendar import CalendarEvent


class UserRole(str, enum.Enum):
    """Roles de usuario en el sistema."""
    OWNER = "owner"      # Rivera (el dueño del negocio)
    CLIENT = "client"    # Restaurantes, tiendas, etc.
    ADMIN = "admin"      # Administrador del sistema


class User(Base):
    """
    Modelo de usuario del sistema.
    Representa tanto a Rivera (owner) como a sus clientes (restaurantes, tiendas).
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    phone_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
        doc="Número de teléfono en formato internacional (573XXXXXXXXX)",
    )
    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        doc="Nombre completo del usuario o razón social",
    )
    business_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        doc="Nombre del negocio (restaurante, tienda, etc.)",
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole),
        nullable=False,
        default=UserRole.CLIENT,
        doc="Rol del usuario en el sistema",
    )
    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Dirección de entrega en Pereira",
    )
    neighborhood: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="Barrio o sector en Pereira",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Notas adicionales sobre el cliente",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Indica si el usuario está activo",
    )

    # Relaciones
    orders: Mapped[list["Order"]] = relationship(
        "Order",
        back_populates="client",
        lazy="selectin",
    )
    calendar_events: Mapped[list["CalendarEvent"]] = relationship(
        "CalendarEvent",
        back_populates="client",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} phone={self.phone_number} name={self.full_name}>"
