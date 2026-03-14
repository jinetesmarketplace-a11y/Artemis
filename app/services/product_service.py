"""
Servicio de gestión del catálogo de productos.
"""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product, ProductCategory

logger = logging.getLogger(__name__)


class ProductService:
    """Servicio para operaciones del catálogo de productos."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, product_id: int) -> Product | None:
        """Obtiene un producto por su ID."""
        return await self.db.get(Product, product_id)

    async def search_products(
        self,
        query: str,
        category: str | None = None,
        only_available: bool = True,
    ) -> list[Product]:
        """
        Busca productos por nombre o categoría.

        Args:
            query: Texto a buscar en el nombre del producto
            category: Filtrar por categoría (opcional)
            only_available: Solo mostrar productos disponibles

        Returns:
            Lista de productos que coinciden con la búsqueda
        """
        stmt = select(Product).where(
            Product.name.ilike(f"%{query}%")
        )

        if only_available:
            stmt = stmt.where(Product.is_available == True)

        if category:
            try:
                cat = ProductCategory(category)
                stmt = stmt.where(Product.category == cat)
            except ValueError:
                logger.warning(f"Categoría desconocida: {category}")

        stmt = stmt.order_by(Product.name).limit(20)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_category(self, category: ProductCategory) -> list[Product]:
        """
        Obtiene todos los productos de una categoría.

        Args:
            category: Categoría del producto

        Returns:
            Lista de productos disponibles de la categoría
        """
        result = await self.db.execute(
            select(Product)
            .where(
                Product.category == category,
                Product.is_available == True,
            )
            .order_by(Product.name)
        )
        return list(result.scalars().all())

    async def update_price(self, product_id: int, new_price: float) -> Product | None:
        """
        Actualiza el precio de un producto.

        Args:
            product_id: ID del producto
            new_price: Nuevo precio en pesos colombianos

        Returns:
            Producto actualizado o None si no existe
        """
        product = await self.get_by_id(product_id)
        if not product:
            return None

        old_price = product.base_price
        product.base_price = new_price
        await self.db.flush()

        logger.info(
            f"Precio actualizado: {product.name} | "
            f"Antes: ${old_price:,} | Ahora: ${new_price:,}"
        )
        return product

    async def toggle_availability(self, product_id: int) -> Product | None:
        """
        Cambia la disponibilidad de un producto (activo/inactivo).

        Args:
            product_id: ID del producto

        Returns:
            Producto actualizado o None si no existe
        """
        product = await self.get_by_id(product_id)
        if not product:
            return None

        product.is_available = not product.is_available
        await self.db.flush()

        status = "disponible" if product.is_available else "no disponible"
        logger.info(f"Producto {product.name} ahora está {status}")
        return product
