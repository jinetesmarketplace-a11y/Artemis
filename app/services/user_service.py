"""
Servicio de gestión de usuarios (Rivera y sus clientes).
"""

import logging

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole

logger = logging.getLogger(__name__)


class UserService:
    """Servicio para operaciones CRUD de usuarios."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_phone(self, phone_number: str) -> User | None:
        """
        Busca un usuario por número de teléfono.

        Args:
            phone_number: Número en formato internacional (573XXXXXXXXX)

        Returns:
            Usuario encontrado o None
        """
        result = await self.db.execute(
            select(User).where(User.phone_number == phone_number)
        )
        return result.scalar_one_or_none()

    async def get_or_create_client(
        self, phone_number: str, full_name: str
    ) -> tuple[User, bool]:
        """
        Obtiene un cliente existente o crea uno nuevo.

        Args:
            phone_number: Número de teléfono
            full_name: Nombre del contacto

        Returns:
            Tupla (usuario, fue_creado)
        """
        existing = await self.get_by_phone(phone_number)
        if existing:
            return existing, False

        new_user = User(
            phone_number=phone_number,
            full_name=full_name,
            role=UserRole.CLIENT,
        )
        self.db.add(new_user)
        await self.db.flush()  # Para obtener el ID sin commit

        logger.info(f"Nuevo cliente creado: {phone_number} ({full_name})")
        return new_user, True

    async def search_clients(self, query: str) -> list[User]:
        """
        Busca clientes por nombre o número de teléfono.

        Args:
            query: Texto de búsqueda

        Returns:
            Lista de usuarios que coinciden
        """
        search_term = f"%{query}%"
        result = await self.db.execute(
            select(User)
            .where(
                User.is_active == True,
                or_(
                    User.full_name.ilike(search_term),
                    User.business_name.ilike(search_term),
                    User.phone_number.like(search_term),
                ),
            )
            .limit(10)
        )
        return list(result.scalars().all())

    async def update_client(
        self, phone_number: str, **kwargs
    ) -> User | None:
        """
        Actualiza los datos de un cliente.

        Args:
            phone_number: Teléfono del cliente
            **kwargs: Campos a actualizar

        Returns:
            Usuario actualizado o None si no existe
        """
        user = await self.get_by_phone(phone_number)
        if not user:
            return None

        allowed_fields = {"full_name", "business_name", "address", "neighborhood", "notes"}
        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(user, field, value)

        await self.db.flush()
        logger.info(f"Cliente actualizado: {phone_number}")
        return user
