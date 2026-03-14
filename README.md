# 🤖 Rivera Assistant

Asistente de IA por WhatsApp para distribuidores de alimentos en Mercasa, Pereira (Colombia).

Rivera Assistant ayuda a un distribuidor de alimentos a gestionar su operación diaria: pedidos, precios, facturación, calendario y comunicación con restaurantes — todo desde WhatsApp.

---

## Arquitectura

```
┌──────────────┐     HTTPS/Webhook      ┌──────────────────┐
│   WhatsApp   │ ────────────────────►   │    FastAPI App    │
│  Cloud API   │ ◄────────────────────   │   (puerto 8000)   │
│   (Meta)     │     Envío de mensajes   │                   │
└──────────────┘                         │  ┌─────────────┐  │
                                         │  │   Agente IA  │  │
                                         │  │  (LLM Tools) │  │
                                         │  └──────┬──────┘  │
                                         │         │         │
                                         │  ┌──────▼──────┐  │
                                         │  │  Servicios   │  │
                                         │  │  de Negocio  │  │
                                         │  └──────┬──────┘  │
                                         └─────────┼─────────┘
                                                   │
                                         ┌─────────▼─────────┐
                                         │   PostgreSQL 16    │
                                         │   (Docker Volume)  │
                                         └───────────────────┘
```

### Stack tecnológico

| Componente | Tecnología |
|---|---|
| Backend | Python 3.11 + FastAPI |
| Base de datos | PostgreSQL 16 (async via SQLAlchemy + asyncpg) |
| Migraciones | Alembic |
| LLM | Configurable: Gemini (default), OpenAI, Groq |
| Mensajería | WhatsApp Cloud API (Meta) |
| PDFs | WeasyPrint + Jinja2 |
| Infraestructura | Docker + Docker Compose |

---

## Estructura del proyecto

```
rivera-assistant/
├── docker-compose.yml          # Orquestación de contenedores
├── Dockerfile                  # Imagen de la aplicación
├── .env.example                # Variables de entorno (copiar a .env)
├── requirements.txt            # Dependencias Python
├── alembic.ini                 # Configuración de migraciones
├── alembic/
│   ├── env.py                  # Entorno async de Alembic
│   └── versions/               # Archivos de migración
├── app/
│   ├── main.py                 # Punto de entrada FastAPI
│   ├── config.py               # Settings con pydantic-settings
│   ├── database.py             # Motor async SQLAlchemy
│   ├── whatsapp/
│   │   ├── webhook.py          # Verificación + recepción de mensajes
│   │   ├── sender.py           # Envío de mensajes (texto, botones, docs)
│   │   └── models.py           # Modelos Pydantic del payload de Meta
│   ├── llm/
│   │   ├── provider.py         # Interfaz abstracta + fábrica
│   │   ├── gemini.py           # Google Gemini
│   │   ├── openai_provider.py  # OpenAI
│   │   └── groq_provider.py    # Groq (Llama, Mixtral)
│   ├── agent/
│   │   ├── core.py             # Procesamiento de mensajes entrantes
│   │   ├── tools.py            # Herramientas que el LLM puede invocar
│   │   ├── prompts.py          # System prompts en español
│   │   └── conversation.py     # Historial de conversación en memoria
│   ├── models/                 # Modelos SQLAlchemy
│   │   ├── user.py             # Usuarios (Rivera + clientes)
│   │   ├── product.py          # Productos con precios por unidad
│   │   ├── order.py            # Pedidos + ítems
│   │   ├── invoice.py          # Facturas/recibos
│   │   └── calendar.py         # Eventos del calendario
│   ├── services/               # Lógica de negocio
│   │   ├── user_service.py     # CRUD de usuarios/clientes
│   │   ├── product_service.py  # Gestión de productos y precios
│   │   ├── order_service.py    # Procesamiento de pedidos
│   │   ├── invoice_service.py  # Generación de facturas
│   │   └── calendar_service.py # Calendario + resumen diario
│   ├── utils/
│   │   ├── formatters.py       # Formato COP, fechas en español
│   │   └── pdf_generator.py    # Generación de PDFs con WeasyPrint
│   └── templates/
│       └── invoice_template.html  # Plantilla HTML para facturas
└── tests/
    ├── conftest.py             # Fixtures (BD en memoria, cliente async)
    └── test_whatsapp.py        # Tests del webhook
```

---

## Instalación y ejecución local

### Prerrequisitos

- [Docker](https://docs.docker.com/get-docker/) y Docker Compose instalados
- Cuenta en [Meta for Developers](https://developers.facebook.com/) con app de WhatsApp Business
- API Key de un proveedor LLM (recomendado: [Google AI Studio](https://aistudio.google.com/) para Gemini gratuito)

### Paso 1: Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/rivera-assistant.git
cd rivera-assistant
```

### Paso 2: Configurar variables de entorno

```bash
cp .env.example .env
```

Editar `.env` con tus credenciales reales:

```env
# WhatsApp Cloud API
WHATSAPP_TOKEN=EAAxxxxx...           # Token de tu app de Meta
WHATSAPP_PHONE_NUMBER_ID=1234567890  # ID de tu número de WhatsApp Business
WHATSAPP_VERIFY_TOKEN=mi_token_seguro  # Un string secreto que tú defines

# LLM (Gemini por defecto)
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIzaxxxxx...          # Tu API key de Google AI Studio

# Rivera
RIVERA_PHONE=573XXXXXXXXX           # Número de Rivera
```

### Paso 3: Levantar con Docker Compose

```bash
docker compose up --build
```

La aplicación estará disponible en `http://localhost:8000`.

Verificar que funciona:
```bash
curl http://localhost:8000/health
# {"estado": "saludable", "entorno": "development"}
```

### Paso 4: Crear las tablas de la base de datos

En modo `development`, las tablas se crean automáticamente al iniciar la app.

Para producción, usar Alembic:

```bash
# Generar migración inicial
docker compose exec app alembic revision --autogenerate -m "tablas_iniciales"

# Aplicar migraciones
docker compose exec app alembic upgrade head
```

### Paso 5: Configurar el webhook en Meta

1. Ir a tu app en [Meta for Developers](https://developers.facebook.com/)
2. En WhatsApp → Configuración → Webhooks
3. URL del webhook: `https://tu-dominio.com/webhook/whatsapp`
4. Token de verificación: el mismo que pusiste en `WHATSAPP_VERIFY_TOKEN`
5. Suscribirse al campo: `messages`

> **Nota para desarrollo local:** Usa [ngrok](https://ngrok.com/) para exponer tu localhost:
> ```bash
> ngrok http 8000
> ```
> Y usa la URL de ngrok como webhook URL en Meta.

---

## Uso desde WhatsApp

Una vez configurado, Rivera puede enviar mensajes al número de WhatsApp Business y el asistente responderá.

### Comandos disponibles

| Mensaje | Función |
|---|---|
| `ayuda` / `menú` | Ver las opciones disponibles |
| `¿Cuánto cuesta el tomate?` | Consultar precios de productos |
| `Hacer un pedido de 5kg de papa para Restaurante X` | Registrar un pedido |
| `Ver mis pedidos de hoy` | Consultar pedidos del día |
| `Resumen del día` | Resumen de actividad: pedidos, calendario, facturas |
| `Agendar entrega para el jueves a las 6am` | Crear evento en el calendario |
| `Generar factura del pedido #3` | Generar factura en PDF |
| `reiniciar` | Limpiar historial de conversación |

### Ejemplo de conversación

```
Rivera: Hola, ¿cuánto cuesta el tomate hoy?

Asistente: Buenos días 👋
El tomate chonto está a $3.500/kg hoy en Mercasa.
¿Te hago algún pedido?

Rivera: Sí, 20kg de tomate y 10kg de cebolla para Restaurante El Buen Sabor

Asistente: Perfecto, te confirmo el pedido:
📦 Pedido para Restaurante El Buen Sabor
• 20 kg Tomate chonto — $70.000
• 10 kg Cebolla cabezona — $25.000
💰 Total: $95.000
📅 Entrega: Mañana

¿Lo confirmo?
```

---

## Modelo de datos

```
┌─────────┐     ┌──────────┐     ┌────────────┐
│  Users  │────►│  Orders  │────►│ OrderItems │
│         │     │          │     │            │
│ Rivera  │     │ status   │     │ product_id │
│ clients │     │ total    │     │ quantity   │
│ admin   │     │ delivery │     │ unit_price │
└────┬────┘     └────┬─────┘     └────────────┘
     │               │
     │          ┌────▼─────┐     ┌──────────┐
     │          │ Invoices │     │ Products │
     │          │          │     │          │
     │          │ FAC-2026 │     │ name     │
     │          │ pdf_path │     │ price    │
     │          └──────────┘     │ category │
     │                           └──────────┘
     │
     │          ┌──────────────┐
     └────────►│CalendarEvents│
               │              │
               │ title        │
               │ event_date   │
               │ event_type   │
               └──────────────┘
```

---

## Proveedor LLM configurable

Cambia el proveedor editando `.env`:

```env
# Opción 1: Google Gemini (recomendado para MVP — tier gratuito generoso)
LLM_PROVIDER=gemini
GEMINI_API_KEY=tu_key
GEMINI_MODEL=gemini-1.5-flash

# Opción 2: OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=tu_key
OPENAI_MODEL=gpt-4o-mini

# Opción 3: Groq (rápido, modelos open source)
LLM_PROVIDER=groq
GROQ_API_KEY=tu_key
GROQ_MODEL=llama-3.1-8b-instant
```

No necesitas cambiar código. Solo `.env` y reiniciar.

---

## Desarrollo

### Ver logs en tiempo real

```bash
docker compose logs -f app
```

### Hot reload

El volumen `./app:/app/app` en docker-compose.yml hace que los cambios en código se reflejen automáticamente (uvicorn con `--reload`).

### Acceder a la base de datos

```bash
docker compose exec postgres psql -U rivera -d rivera_db
```

### Documentación de la API

En modo development, la documentación interactiva está disponible en:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Ejecutar tests

```bash
docker compose exec app pytest tests/ -v
```

---

## Variables de entorno

| Variable | Requerida | Default | Descripción |
|---|---|---|---|
| `WHATSAPP_TOKEN` | Sí | — | Token de acceso de Meta |
| `WHATSAPP_PHONE_NUMBER_ID` | Sí | — | ID del número de WhatsApp Business |
| `WHATSAPP_VERIFY_TOKEN` | Sí | — | Token para verificar webhook |
| `LLM_PROVIDER` | No | `gemini` | Proveedor LLM: gemini, openai, groq |
| `GEMINI_API_KEY` | Si LLM=gemini | — | API key de Google Gemini |
| `OPENAI_API_KEY` | Si LLM=openai | — | API key de OpenAI |
| `GROQ_API_KEY` | Si LLM=groq | — | API key de Groq |
| `DATABASE_URL` | No | PostgreSQL local | URL de conexión async |
| `RIVERA_PHONE` | Sí | — | Número de Rivera (573XXXXXXXXX) |
| `APP_ENV` | No | `development` | Entorno de ejecución |
| `LOG_LEVEL` | No | `INFO` | Nivel de logs |

---

## Costos estimados del MVP

| Concepto | Costo mensual |
|---|---|
| VPS (Hetzner CX22 o DigitalOcean) | $5-10 USD |
| WhatsApp Cloud API | Gratis (1,000 conversaciones/mes) |
| Gemini API (tier gratuito) | $0 |
| Dominio (opcional) | $1-2 USD |
| **Total** | **~$6-12 USD/mes** |

---

## Roadmap

- [x] Webhook de WhatsApp Cloud API
- [x] Agente conversacional con LLM configurable
- [x] Gestión de productos y precios
- [x] Sistema de pedidos
- [x] Generación de facturas PDF
- [x] Calendario interno con resumen diario
- [ ] Function calling real con el LLM (actualmente conversacional)
- [ ] Envío de PDFs por WhatsApp
- [ ] Precios diferenciados por cliente/restaurante
- [ ] Resumen diario automático a las 4:00 AM
- [ ] Integración con email (enviar facturas por correo)
- [ ] Dashboard web para Rivera
- [ ] Acceso para proveedores (escribirle al asistente de Rivera)
- [ ] Multi-tenant (asistentes para múltiples distribuidores)

---

## Licencia

Proyecto privado. Todos los derechos reservados.
