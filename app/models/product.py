"""
Modelo de productos con precios.
Gestiona el catálogo de alimentos que Rivera distribuye.
"""

import enum
from decimal import Decimal

from sqlalchemy import Boolean, Enum, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ProductCategory(str, enum.Enum):
    """Categorías de productos de alimentos."""
    FRUTAS = "frutas"
    VERDURAS = "verduras"
    CARNES = "carnes"
    LACTEOS = "lácteos"
    ABARROTES = "abarrotes"
    OTROS = "otros"


class Product(Base):
    """
    Modelo de producto del catálogo.
    Representa un alimento que Rivera distribuye con su precio base.
    """
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        doc="Nombre del producto (ej: Tomate chonto, Papa criolla)",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Descripción adicional del producto",
    )
    category: Mapped[ProductCategory] = mapped_column(
        Enum(ProductCategory),
        nullable=False,
        default=ProductCategory.OTROS,
        index=True,
        doc="Categoría del producto",
    )
    unit: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="kg",
        doc="Unidad de medida: kg, unidad, caja, bulto, etc.",
    )
    base_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Precio base en pesos colombianos (COP) por unidad",
    )
    min_order_quantity: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("1.0"),
        doc="Cantidad mínima de pedido",
    )
    is_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Indica si el producto está disponible actualmente",
    )
    sku: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        unique=True,
        doc="Código SKU interno del producto",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Notas sobre temporada, proveedor, etc.",
    )

    def __repr__(self) -> str:
        return (
            f"<Product id={self.id} name={self.name} "
            f"price={self.base_price} unit={self.unit}>"
        )

    @property
    def formatted_price(self) -> str:
        """Precio formateado en pesos colombianos."""
        price = int(self.base_price)
        return f"${price:,}".replace(",", ".")
