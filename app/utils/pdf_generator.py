"""
Generador de PDFs para facturas de Rivera Assistant.
Usa WeasyPrint + Jinja2 para convertir plantillas HTML a PDF.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

logger = logging.getLogger(__name__)

# Directorio donde se guardan los PDFs generados
INVOICES_OUTPUT_DIR = Path("invoices")
# Directorio de las plantillas HTML
TEMPLATES_DIR = Path("app/templates")


def _get_jinja_env() -> Environment:
    """Crea y configura el entorno de Jinja2."""
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def _format_currency(amount: Any) -> str:
    """Filtro de Jinja2 para formatear moneda colombiana."""
    value = int(float(str(amount)))
    return f"${value:,}".replace(",", ".")


async def generate_invoice_pdf(invoice: Any) -> str:
    """
    Genera un PDF de la factura y lo guarda en disco.

    Args:
        invoice: Objeto Invoice con sus relaciones cargadas

    Returns:
        Ruta relativa al archivo PDF generado

    Raises:
        RuntimeError: Si hay un error generando el PDF
    """
    try:
        # Importar WeasyPrint aquí para no retrasar el inicio
        from weasyprint import HTML

        # Asegurar que el directorio de salida existe
        INVOICES_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Preparar datos para la plantilla
        context = _build_invoice_context(invoice)

        # Renderizar la plantilla HTML
        env = _get_jinja_env()
        env.filters["currency"] = _format_currency
        template = env.get_template("invoice_template.html")
        html_content = template.render(**context)

        # Nombre del archivo PDF
        safe_number = invoice.invoice_number.replace("/", "-")
        pdf_filename = f"{safe_number}.pdf"
        pdf_path = INVOICES_OUTPUT_DIR / pdf_filename

        # Generar el PDF con WeasyPrint
        HTML(string=html_content).write_pdf(str(pdf_path))

        logger.info(f"PDF generado: {pdf_path}")
        return str(pdf_path)

    except Exception as e:
        logger.error(f"Error generando PDF para factura {invoice.invoice_number}: {e}", exc_info=True)
        raise RuntimeError(f"Error al generar el PDF de la factura: {e}") from e


def _build_invoice_context(invoice: Any) -> dict:
    """
    Construye el contexto de datos para la plantilla HTML.

    Args:
        invoice: Objeto Invoice con relaciones cargadas

    Returns:
        Diccionario de datos para la plantilla Jinja2
    """
    order = invoice.order
    client = invoice.client

    items = []
    if order and order.items:
        for item in order.items:
            items.append({
                "producto": item.product_name,
                "cantidad": float(item.quantity),
                "unidad": item.unit,
                "precio_unitario": float(item.unit_price),
                "subtotal": float(item.subtotal),
            })

    return {
        "factura": {
            "numero": invoice.invoice_number,
            "fecha_emision": invoice.issue_date.strftime("%d/%m/%Y"),
            "fecha_vencimiento": (
                invoice.due_date.strftime("%d/%m/%Y") if invoice.due_date else "N/A"
            ),
            "estado": invoice.status.value.upper(),
            "notas": invoice.notes or "",
            "metodo_pago": invoice.payment_method or "",
        },
        "cliente": {
            "nombre": client.full_name if client else "N/A",
            "negocio": client.business_name if client else "",
            "telefono": client.phone_number if client else "",
            "direccion": client.address if client else "",
            "barrio": client.neighborhood if client else "",
        },
        "items": items,
        "totales": {
            "subtotal": float(invoice.subtotal),
            "descuento": float(invoice.discount_amount),
            "impuestos": float(invoice.tax_amount),
            "total": float(invoice.total_amount),
        },
        "generado_en": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
