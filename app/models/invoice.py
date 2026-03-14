"""
Modelo de facturas y recibos.
Gestiona la documentación de cobro de los pedidos.
"""

import enum
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.user import User


class InvoiceStatus(str, enum.Enum):
    """Estados posibles de una factura."""
    PENDIENTE = "pendiente"    # Generada pero sin pago
    PAGADA = "pagada"          # Pagada por el cliente
    VENCIDA = "vencida"        # Venció el plazo de pago
    ANULADA = "anulada"        # Anulada por error o devolución


class Invoice(Base):
    """
    Factura o recibo de un pedido.
    Registra el documento de cobro y su estado de pago.
    """
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        doc="Número de factura (ej: FAC-2024-0001)",
    )
    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        doc="ID del pedido al que corresponde esta factura",
    )
    client_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        doc="ID del cliente facturado",
    )
    status: Mapped[InvoiceStatus] = mapped_column(
        Enum(InvoiceStatus),
        nullable=False,
        default=InvoiceStatus.PENDIENTE,
        doc="Estado de la factura",
    )
    issue_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        doc="Fecha de emisión de la factura",
    )
    due_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        doc="Fecha límite de pago",
    )
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        doc="Subtotal antes de descuentos e impuestos",
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        doc="Descuento aplicado en pesos colombianos",
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        doc="Valor del IVA u otros impuestos",
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        doc="Total final a pagar en pesos colombianos",
    )
    payment_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        doc="Método de pago: efectivo, transferencia, nequi, etc.",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Notas adicionales en la factura",
    )
    pdf_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        doc="Ruta del archivo PDF generado",
    )

    # Relaciones
    order: Mapped["Order"] = relationship(
        "Order",
        back_populates="invoices",
        lazy="selectin",
    )
    client: Mapped["User"] = relationship(
        "User",
        foreign_keys=[client_id],
        lazy="selectin",
    )

    @property
    def formatted_total(self) -> str:
        """Total formateado en pesos colombianos."""
        total = int(self.total_amount)
        return f"${total:,}".replace(",", ".")

    def __repr__(self) -> str:
        return (
            f"<Invoice id={self.id} number={self.invoice_number} "
            f"total={self.total_amount} status={self.status}>"
        )
