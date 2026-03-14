"""
Definición de herramientas que el agente LLM puede utilizar.
Cada herramienta conecta la IA con los servicios de negocio.
"""

import json
import logging
from datetime import date, datetime
from typing import Any

from app.database import get_db_session

logger = logging.getLogger(__name__)


# ── Definición de herramientas para el LLM ───────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "name": "buscar_productos",
        "description": (
            "Busca productos disponibles con sus precios actuales. "
            "Útil cuando el usuario pregunta por precios o disponibilidad."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Nombre o parte del nombre del producto a buscar",
                },
                "categoria": {
                    "type": "string",
                    "description": "Categoría del producto (frutas, verduras, carnes, lácteos, abarrotes)",
                    "enum": ["frutas", "verduras", "carnes", "lácteos", "abarrotes", "otros"],
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "crear_pedido",
        "description": (
            "Registra un nuevo pedido de un cliente. "
            "Requiere confirmación del usuario antes de guardar."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "cliente_telefono": {
                    "type": "string",
                    "description": "Número de teléfono del cliente",
                },
                "items": {
                    "type": "array",
                    "description": "Lista de productos del pedido",
                    "items": {
                        "type": "object",
                        "properties": {
                            "producto_nombre": {"type": "string"},
                            "cantidad": {"type": "number"},
                            "unidad": {"type": "string", "description": "kg, unidades, cajas, etc."},
                        },
                        "required": ["producto_nombre", "cantidad"],
                    },
                },
                "fecha_entrega": {
                    "type": "string",
                    "description": "Fecha de entrega en formato YYYY-MM-DD",
                },
                "notas": {
                    "type": "string",
                    "description": "Notas adicionales del pedido",
                },
            },
            "required": ["cliente_telefono", "items"],
        },
    },
    {
        "name": "consultar_pedidos",
        "description": "Consulta los pedidos de un cliente o del día.",
        "parameters": {
            "type": "object",
            "properties": {
                "cliente_telefono": {
                    "type": "string",
                    "description": "Teléfono del cliente (opcional, si no se da trae los del día)",
                },
                "fecha": {
                    "type": "string",
                    "description": "Fecha a consultar en formato YYYY-MM-DD (por defecto hoy)",
                },
                "estado": {
                    "type": "string",
                    "description": "Filtrar por estado del pedido",
                    "enum": ["pendiente", "en_proceso", "entregado", "cancelado"],
                },
            },
            "required": [],
        },
    },
    {
        "name": "ver_calendario",
        "description": "Consulta los eventos del calendario de entregas y citas.",
        "parameters": {
            "type": "object",
            "properties": {
                "fecha_inicio": {
                    "type": "string",
                    "description": "Fecha de inicio en formato YYYY-MM-DD (por defecto hoy)",
                },
                "fecha_fin": {
                    "type": "string",
                    "description": "Fecha de fin en formato YYYY-MM-DD (por defecto en 7 días)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "crear_evento_calendario",
        "description": "Crea un nuevo evento en el calendario.",
        "parameters": {
            "type": "object",
            "properties": {
                "titulo": {"type": "string", "description": "Título del evento"},
                "fecha": {"type": "string", "description": "Fecha en formato YYYY-MM-DD"},
                "hora": {"type": "string", "description": "Hora en formato HH:MM"},
                "descripcion": {"type": "string", "description": "Descripción del evento"},
                "cliente_telefono": {
                    "type": "string",
                    "description": "Teléfono del cliente relacionado (opcional)",
                },
            },
            "required": ["titulo", "fecha"],
        },
    },
    {
        "name": "generar_factura",
        "description": "Genera una factura/recibo para un pedido.",
        "parameters": {
            "type": "object",
            "properties": {
                "pedido_id": {
                    "type": "integer",
                    "description": "ID del pedido para facturar",
                },
            },
            "required": ["pedido_id"],
        },
    },
    {
        "name": "resumen_del_dia",
        "description": "Genera un resumen completo de la actividad del día.",
        "parameters": {
            "type": "object",
            "properties": {
                "fecha": {
                    "type": "string",
                    "description": "Fecha del resumen en formato YYYY-MM-DD (por defecto hoy)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "buscar_cliente",
        "description": "Busca información de un cliente por nombre o teléfono.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Nombre o número de teléfono del cliente",
                },
            },
            "required": ["query"],
        },
    },
]


# ── Implementación de las herramientas ────────────────────────────────────────

async def buscar_productos(query: str, categoria: str | None = None) -> dict[str, Any]:
    """Busca productos en la base de datos."""
    try:
        from app.services.product_service import ProductService
        async with get_db_session() as db:
            service = ProductService(db)
            products = await service.search_products(query=query, category=categoria)
            return {
                "exito": True,
                "productos": [
                    {
                        "id": p.id,
                        "nombre": p.name,
                        "precio": p.base_price,
                        "unidad": p.unit,
                        "categoria": p.category,
                        "disponible": p.is_available,
                    }
                    for p in products
                ],
            }
    except Exception as e:
        logger.error(f"Error en buscar_productos: {e}")
        return {"exito": False, "error": str(e)}


async def consultar_pedidos(
    cliente_telefono: str | None = None,
    fecha: str | None = None,
    estado: str | None = None,
) -> dict[str, Any]:
    """Consulta pedidos según los filtros dados."""
    try:
        from app.services.order_service import OrderService
        fecha_obj = date.fromisoformat(fecha) if fecha else date.today()
        async with get_db_session() as db:
            service = OrderService(db)
            orders = await service.get_orders(
                phone_number=cliente_telefono,
                order_date=fecha_obj,
                status=estado,
            )
            return {
                "exito": True,
                "fecha": fecha_obj.isoformat(),
                "total_pedidos": len(orders),
                "pedidos": [
                    {
                        "id": o.id,
                        "cliente": o.client.full_name if o.client else "Desconocido",
                        "estado": o.status,
                        "total": float(o.total_amount),
                        "fecha_entrega": o.delivery_date.isoformat() if o.delivery_date else None,
                    }
                    for o in orders
                ],
            }
    except Exception as e:
        logger.error(f"Error en consultar_pedidos: {e}")
        return {"exito": False, "error": str(e)}


async def ver_calendario(
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
) -> dict[str, Any]:
    """Consulta eventos del calendario."""
    try:
        from app.services.calendar_service import CalendarService
        start = date.fromisoformat(fecha_inicio) if fecha_inicio else date.today()
        end = date.fromisoformat(fecha_fin) if fecha_fin else None
        async with get_db_session() as db:
            service = CalendarService(db)
            events = await service.get_events(start_date=start, end_date=end)
            return {
                "exito": True,
                "eventos": [
                    {
                        "id": e.id,
                        "titulo": e.title,
                        "fecha": e.event_date.isoformat(),
                        "hora": e.event_time.strftime("%H:%M") if e.event_time else None,
                        "descripcion": e.description,
                    }
                    for e in events
                ],
            }
    except Exception as e:
        logger.error(f"Error en ver_calendario: {e}")
        return {"exito": False, "error": str(e)}


async def resumen_del_dia(fecha: str | None = None) -> dict[str, Any]:
    """Genera un resumen del día."""
    try:
        from app.services.order_service import OrderService
        from app.services.calendar_service import CalendarService
        fecha_obj = date.fromisoformat(fecha) if fecha else date.today()
        async with get_db_session() as db:
            order_service = OrderService(db)
            calendar_service = CalendarService(db)
            orders = await order_service.get_orders(order_date=fecha_obj)
            events = await calendar_service.get_events(start_date=fecha_obj, end_date=fecha_obj)

            total_revenue = sum(float(o.total_amount) for o in orders)
            return {
                "exito": True,
                "fecha": fecha_obj.isoformat(),
                "pedidos": {
                    "total": len(orders),
                    "pendientes": sum(1 for o in orders if o.status == "pendiente"),
                    "entregados": sum(1 for o in orders if o.status == "entregado"),
                    "ingreso_total": total_revenue,
                },
                "eventos_hoy": len(events),
                "eventos": [
                    {"titulo": e.title, "hora": e.event_time.strftime("%H:%M") if e.event_time else "Todo el día"}
                    for e in events
                ],
            }
    except Exception as e:
        logger.error(f"Error en resumen_del_dia: {e}")
        return {"exito": False, "error": str(e)}


# ── Dispatcher de herramientas ────────────────────────────────────────────────

TOOL_FUNCTIONS: dict[str, Any] = {
    "buscar_productos": buscar_productos,
    "consultar_pedidos": consultar_pedidos,
    "ver_calendario": ver_calendario,
    "resumen_del_dia": resumen_del_dia,
}


async def execute_tool(tool_name: str, arguments: dict[str, Any]) -> str:
    """
    Ejecuta una herramienta por nombre y retorna el resultado como JSON.

    Args:
        tool_name: Nombre de la herramienta a ejecutar
        arguments: Argumentos para la herramienta

    Returns:
        Resultado en formato JSON string
    """
    func = TOOL_FUNCTIONS.get(tool_name)
    if not func:
        return json.dumps({"exito": False, "error": f"Herramienta '{tool_name}' no encontrada"})

    try:
        result = await func(**arguments)
        return json.dumps(result, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Error ejecutando herramienta '{tool_name}': {e}", exc_info=True)
        return json.dumps({"exito": False, "error": str(e)})
