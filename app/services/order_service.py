"""
Servicio de gestión de pedidos.
"""

import logging
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderItem, OrderStatus
from app.models.user import User

logger = logging.getLogger(__name__)


class OrderService:
    """Servicio para operaciones de pedidos."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, order_id: int) -> Order | None:
        """Obtiene un pedido por su ID."""
        return await self.db.get(Order, order_id)

    async def get_orders(
        self,
        phone_number: str | None = None,
        order_date: date | None = None,
        status: str | None = None,
    ) -> list[Order]:
        """
        Consulta pedidos con filtros opcionales.

        Args:
            phone_number: Filtrar por teléfono del cliente
            order_date: Filtrar por fecha de entrega
            status: Filtrar por estado del pedido

        Returns:
            Lista de pedidos que coinciden con los filtros
        """
        stmt = select(Order)

        if phone_number:
            stmt = stmt.join(User, Order.client_id == User.id).where(
                User.phone_number == phone_number
            )

        if order_date:
            stmt = stmt.where(Order.delivery_date == order_date)

        if status:
            try:
                order_status = OrderStatus(status)
                stmt = stmt.where(Order.status == order_status)
            except ValueError:
                logger.warning(f"Estado de pedido desconocido: {status}")

        stmt = stmt.order_by(Order.created_at.desc()).limit(50)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_order(
        self,
        client: User,
        items: list[dict],
        delivery_date: date | None = None,
        notes: str | None = None,
        whatsapp_message_id: str | None = None,
    ) -> Order:
        """
        Crea un nuevo pedido con sus ítems.

        Args:
            client: Usuario cliente
            items: Lista de dicts con product_id, product_name, quantity, unit, unit_price
            delivery_date: Fecha de entrega solicitada
            notes: Notas del pedido
            whatsapp_message_id: ID del mensaje de WhatsApp origen

        Returns:
            Pedido creado
        """
        order = Order(
            client_id=client.id,
            status=OrderStatus.PENDIENTE,
            delivery_date=delivery_date,
            delivery_address=client.address,
            notes=notes,
            whatsapp_message_id=whatsapp_message_id,
            total_amount=Decimal("0.00"),
        )
        self.db.add(order)
        await self.db.flush()  # Obtener el ID del pedido

        total = Decimal("0.00")
        for item_data in items:
            item = OrderItem(
                order_id=order.id,
                product_id=item_data.get("product_id"),
                product_name=item_data["product_name"],
                quantity=Decimal(str(item_data["quantity"])),
                unit=item_data.get("unit", "kg"),
                unit_price=Decimal(str(item_data["unit_price"])),
            )
            self.db.add(item)
            total += item.subtotal

        order.total_amount = total
        await self.db.flush()

        logger.info(
            f"Pedido creado: #{order.id} | Cliente: {client.full_name} | "
            f"Total: ${total:,.0f} COP"
        )
        return order

    async def update_status(
        self, order_id: int, new_status: OrderStatus
    ) -> Order | None:
        """
        Actualiza el estado de un pedido.

        Args:
            order_id: ID del pedido
            new_status: Nuevo estado

        Returns:
            Pedido actualizado o None si no existe
        """
        order = await self.get_by_id(order_id)
        if not order:
            return None

        old_status = order.status
        order.status = new_status
        await self.db.flush()

        logger.info(
            f"Pedido #{order_id} actualizado: {old_status} → {new_status}"
        )
        return order
