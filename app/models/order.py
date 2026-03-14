"""
Modelos de pedidos y sus ítems.
Representa las órdenes de compra de los clientes de Rivera.
"""

import enum
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.product import Product
    from app.models.invoice import Invoice


class OrderStatus(str, enum.Enum):
    """Estados posibles de un pedido."""
    PENDIENTE = "pendiente"
    EN_PROCESO = "en_proceso"
    LISTO = "listo"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"


class Order(Base):
    """
    Pedido de un cliente.
    Agrupa los ítems del pedido y gestiona su ciclo de vida.
    """
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        doc="ID del cliente que hizo el pedido",
    )
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus),
        nullable=False,
        default=OrderStatus.PENDIENTE,
        index=True,
        doc="Estado actual del pedido",
    )
    delivery_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
        doc="Fecha de entrega solicitada",
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        doc="Monto total del pedido en pesos colombianos",
    )
    delivery_address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Dirección de entrega (puede diferir de la del cliente)",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Notas o instrucciones especiales del pedido",
    )
    whatsapp_message_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="ID del mensaje de WhatsApp que originó el pedido",
    )

    # Relaciones
    client: Mapped["User"] = relationship(
        "User",
        back_populates="orders",
        lazy="selectin",
    )
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        "Invoice",
        back_populates="order",
        lazy="selectin",
    )

    def recalculate_total(self) -> None:
        """Recalcula el total del pedido sumando todos los ítems."""
        self.total_amount = sum(
            item.subtotal for item in self.items
        ) or Decimal("0.00")

    def __repr__(self) -> str:
        return (
            f"<Order id={self.id} client_id={self.client_id} "
            f"status={self.status} total={self.total_amount}>"
        )


class OrderItem(Base):
    """Ítem individual dentro de un pedido."""
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="ID del pedido al que pertenece este ítem",
    )
    product_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        doc="ID del producto (puede ser NULL si el producto fue eliminado)",
    )
    product_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        doc="Nombre del producto al momento del pedido (snapshot)",
    )
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        doc="Cantidad pedida",
    )
    unit: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="kg",
        doc="Unidad de medida",
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Precio unitario al momento del pedido (snapshot)",
    )

    # Relaciones
    order: Mapped["Order"] = relationship("Order", back_populates="items")
    product: Mapped["Product | None"] = relationship("Product", lazy="selectin")

    @property
    def subtotal(self) -> Decimal:
        """Subtotal del ítem (cantidad × precio unitario)."""
        return self.quantity * self.unit_price

    def __repr__(self) -> str:
        return (
            f"<OrderItem id={self.id} product={self.product_name} "
            f"qty={self.quantity} price={self.unit_price}>"
        )
