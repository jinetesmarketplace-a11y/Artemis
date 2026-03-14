"""
Servicio de generación y gestión de facturas.
"""

import logging
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invoice import Invoice, InvoiceStatus
from app.models.order import Order

logger = logging.getLogger(__name__)


class InvoiceService:
    """Servicio para operaciones de facturación."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _generate_invoice_number(self, invoice_id: int) -> str:
        """
        Genera el número de factura.
        Formato: FAC-YYYY-NNNN

        Args:
            invoice_id: ID de la factura

        Returns:
            Número de factura formateado
        """
        year = date.today().year
        return f"FAC-{year}-{invoice_id:04d}"

    async def create_from_order(
        self,
        order: Order,
        due_days: int = 1,
        notes: str | None = None,
    ) -> Invoice:
        """
        Genera una factura a partir de un pedido.

        Args:
            order: Pedido a facturar
            due_days: Días para el vencimiento de la factura (default: 1)
            notes: Notas adicionales en la factura

        Returns:
            Factura generada
        """
        issue_date = date.today()
        due_date = issue_date + timedelta(days=due_days)

        # Calcular montos
        subtotal = order.total_amount
        tax_amount = Decimal("0.00")    # Sin IVA para distribución informal
        discount_amount = Decimal("0.00")
        total = subtotal - discount_amount + tax_amount

        # Crear con número temporal
        invoice = Invoice(
            invoice_number="TEMP",
            order_id=order.id,
            client_id=order.client_id,
            status=InvoiceStatus.PENDIENTE,
            issue_date=issue_date,
            due_date=due_date,
            subtotal=subtotal,
            discount_amount=discount_amount,
            tax_amount=tax_amount,
            total_amount=total,
            notes=notes,
        )
        self.db.add(invoice)
        await self.db.flush()  # Obtener el ID

        # Actualizar con el número real
        invoice.invoice_number = self._generate_invoice_number(invoice.id)
        await self.db.flush()

        logger.info(
            f"Factura generada: {invoice.invoice_number} | "
            f"Pedido #{order.id} | Total: ${total:,.0f} COP"
        )
        return invoice

    async def get_by_id(self, invoice_id: int) -> Invoice | None:
        """Obtiene una factura por su ID."""
        return await self.db.get(Invoice, invoice_id)

    async def get_pending_invoices(self, client_id: int | None = None) -> list[Invoice]:
        """
        Obtiene facturas pendientes de cobro.

        Args:
            client_id: Filtrar por cliente (opcional)

        Returns:
            Lista de facturas pendientes
        """
        stmt = select(Invoice).where(
            Invoice.status == InvoiceStatus.PENDIENTE
        )
        if client_id:
            stmt = stmt.where(Invoice.client_id == client_id)
        stmt = stmt.order_by(Invoice.due_date)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def mark_as_paid(
        self,
        invoice_id: int,
        payment_method: str = "efectivo",
    ) -> Invoice | None:
        """
        Marca una factura como pagada.

        Args:
            invoice_id: ID de la factura
            payment_method: Método de pago

        Returns:
            Factura actualizada o None si no existe
        """
        invoice = await self.get_by_id(invoice_id)
        if not invoice:
            return None

        invoice.status = InvoiceStatus.PAGADA
        invoice.payment_method = payment_method
        await self.db.flush()

        logger.info(
            f"Factura {invoice.invoice_number} pagada | "
            f"Método: {payment_method}"
        )
        return invoice

    async def generate_pdf(self, invoice: Invoice) -> str:
        """
        Genera el PDF de una factura y retorna la ruta del archivo.

        Args:
            invoice: Factura a generar en PDF

        Returns:
            Ruta del archivo PDF generado
        """
        from app.utils.pdf_generator import generate_invoice_pdf

        pdf_path = await generate_invoice_pdf(invoice)
        invoice.pdf_path = pdf_path
        await self.db.flush()

        logger.info(f"PDF generado para factura {invoice.invoice_number}: {pdf_path}")
        return pdf_path
