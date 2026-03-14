"""
Funciones de formateo para mensajes de WhatsApp.
Convierte datos de la base de datos en texto legible para WhatsApp.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any


def format_currency(amount: Decimal | float | int) -> str:
    """
    Formatea un monto en pesos colombianos.
    Ejemplo: 45000 → $45.000

    Args:
        amount: Monto a formatear

    Returns:
        String con el monto formateado
    """
    value = int(amount)
    return f"${value:,}".replace(",", ".")


def format_date_spanish(d: date) -> str:
    """
    Formatea una fecha en español.
    Ejemplo: 2024-03-15 → viernes 15 de marzo de 2024

    Args:
        d: Fecha a formatear

    Returns:
        Fecha en español
    """
    DAYS = {
        0: "lunes", 1: "martes", 2: "miércoles", 3: "jueves",
        4: "viernes", 5: "sábado", 6: "domingo",
    }
    MONTHS = {
        1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
        5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
        9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre",
    }
    day_name = DAYS[d.weekday()]
    month_name = MONTHS[d.month]
    return f"{day_name} {d.day} de {month_name} de {d.year}"


def format_order_summary(order: Any) -> str:
    """
    Formatea un resumen de pedido para WhatsApp.

    Args:
        order: Objeto Order de SQLAlchemy

    Returns:
        Texto formateado del pedido
    """
    lines = [
        f"📦 *Pedido #{order.id}*",
        f"👤 Cliente: {order.client.full_name if order.client else 'N/A'}",
        f"📊 Estado: {order.status.value.capitalize().replace('_', ' ')}",
    ]

    if order.delivery_date:
        lines.append(f"🚚 Entrega: {format_date_spanish(order.delivery_date)}")

    if order.items:
        lines.append("\n*Productos:*")
        for item in order.items:
            subtotal = format_currency(item.subtotal)
            lines.append(
                f"  • {item.product_name}: {item.quantity} {item.unit} × "
                f"{format_currency(item.unit_price)} = {subtotal}"
            )

    lines.append(f"\n💰 *Total: {format_currency(order.total_amount)}*")

    if order.notes:
        lines.append(f"📝 Notas: {order.notes}")

    return "\n".join(lines)


def format_product_list(products: list[Any]) -> str:
    """
    Formatea una lista de productos para WhatsApp.

    Args:
        products: Lista de objetos Product

    Returns:
        Texto formateado de los productos
    """
    if not products:
        return "No se encontraron productos disponibles."

    lines = ["📋 *Productos disponibles:*\n"]
    for p in products:
        availability = "✅" if p.is_available else "❌"
        lines.append(
            f"{availability} *{p.name}*\n"
            f"   💰 {format_currency(p.base_price)} por {p.unit}\n"
            f"   📂 {p.category.value.capitalize()}"
        )

    return "\n".join(lines)


def format_calendar_events(events: list[Any]) -> str:
    """
    Formatea los eventos del calendario para WhatsApp.

    Args:
        events: Lista de objetos CalendarEvent

    Returns:
        Texto formateado del calendario
    """
    if not events:
        return "📅 No hay eventos programados."

    # Agrupar por fecha
    events_by_date: dict[date, list] = {}
    for event in events:
        if event.event_date not in events_by_date:
            events_by_date[event.event_date] = []
        events_by_date[event.event_date].append(event)

    lines = ["📅 *Calendario:*\n"]
    for event_date in sorted(events_by_date.keys()):
        lines.append(f"*{format_date_spanish(event_date)}*")
        for event in events_by_date[event_date]:
            time_str = (
                event.event_time.strftime("%H:%M") if event.event_time else "Todo el día"
            )
            status = "✅" if event.is_completed else "🔲"
            lines.append(f"  {status} {time_str} - {event.title}")
        lines.append("")

    return "\n".join(lines).strip()


def format_invoice_summary(invoice: Any) -> str:
    """
    Formatea un resumen de factura para WhatsApp.

    Args:
        invoice: Objeto Invoice de SQLAlchemy

    Returns:
        Texto formateado de la factura
    """
    lines = [
        f"🧾 *Factura {invoice.invoice_number}*",
        f"👤 Cliente: {invoice.client.full_name if invoice.client else 'N/A'}",
        f"📅 Fecha: {format_date_spanish(invoice.issue_date)}",
    ]

    if invoice.due_date:
        lines.append(f"⏰ Vence: {format_date_spanish(invoice.due_date)}")

    status_emoji = {
        "pendiente": "🔴",
        "pagada": "✅",
        "vencida": "⚠️",
        "anulada": "❌",
    }
    emoji = status_emoji.get(invoice.status.value, "❓")
    lines.append(f"{emoji} Estado: {invoice.status.value.capitalize()}")
    lines.append(f"\n💰 *Total: {format_currency(invoice.total_amount)}*")

    if invoice.payment_method:
        lines.append(f"💳 Pago: {invoice.payment_method.capitalize()}")

    return "\n".join(lines)
