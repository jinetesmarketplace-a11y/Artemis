"""
Tests para el webhook de WhatsApp Cloud API.
Verifica la verificación del webhook y el procesamiento de mensajes.
"""

import pytest
from httpx import AsyncClient


# ── Tests de verificación del webhook ────────────────────────────────────────

class TestWebhookVerification:
    """Tests para el endpoint GET /webhook/whatsapp (verificación)."""

    @pytest.mark.asyncio
    async def test_verify_webhook_success(self, client: AsyncClient) -> None:
        """
        La verificación debe retornar el challenge cuando el token es correcto.
        """
        response = await client.get(
            "/webhook/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "tu_token_de_verificacion_webhook",
                "hub.challenge": "desafio_aleatorio_123",
            },
        )
        assert response.status_code == 200
        assert response.text == "desafio_aleatorio_123"

    @pytest.mark.asyncio
    async def test_verify_webhook_wrong_token(self, client: AsyncClient) -> None:
        """
        La verificación debe fallar con 403 si el token es incorrecto.
        """
        response = await client.get(
            "/webhook/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "token_incorrecto",
                "hub.challenge": "desafio_123",
            },
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_verify_webhook_wrong_mode(self, client: AsyncClient) -> None:
        """
        La verificación debe fallar con 403 si el mode no es 'subscribe'.
        """
        response = await client.get(
            "/webhook/whatsapp",
            params={
                "hub.mode": "unsubscribe",
                "hub.verify_token": "tu_token_de_verificacion_webhook",
                "hub.challenge": "desafio_123",
            },
        )
        assert response.status_code == 403


# ── Tests de recepción de mensajes ────────────────────────────────────────────

class TestWebhookReceive:
    """Tests para el endpoint POST /webhook/whatsapp (recepción de mensajes)."""

    def _make_text_payload(
        self, phone: str, message: str, message_id: str = "wamid.test123"
    ) -> dict:
        """Construye un payload de mensaje de texto de WhatsApp."""
        return {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "ENTRY_ID_TEST",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "57300000000",
                                    "phone_number_id": "PHONE_ID_TEST",
                                },
                                "contacts": [
                                    {
                                        "profile": {"name": "Cliente Test"},
                                        "wa_id": phone,
                                    }
                                ],
                                "messages": [
                                    {
                                        "from": phone,
                                        "id": message_id,
                                        "timestamp": "1709000000",
                                        "type": "text",
                                        "text": {"body": message},
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

    @pytest.mark.asyncio
    async def test_receive_message_returns_200(self, client: AsyncClient) -> None:
        """
        El endpoint debe retornar 200 siempre (para evitar reintentos de Meta).
        """
        payload = self._make_text_payload(
            phone="573001234567",
            message="Hola, necesito un pedido",
        )
        response = await client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_receive_invalid_payload_returns_200(self, client: AsyncClient) -> None:
        """
        Incluso con payload inválido, debe retornar 200 (no 4xx).
        """
        response = await client.post(
            "/webhook/whatsapp",
            json={"object": "invalid", "entry": []},
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_receive_status_update_returns_200(self, client: AsyncClient) -> None:
        """
        Las actualizaciones de estado (delivered, read) deben retornar 200.
        """
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "ENTRY_ID",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "57300000000",
                                    "phone_number_id": "PHONE_ID",
                                },
                                "statuses": [
                                    {
                                        "id": "wamid.test",
                                        "status": "delivered",
                                        "timestamp": "1709000001",
                                        "recipient_id": "573001234567",
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }
        response = await client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200


# ── Tests del endpoint de salud ───────────────────────────────────────────────

class TestHealthEndpoints:
    """Tests para los endpoints de sistema."""

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: AsyncClient) -> None:
        """El endpoint raíz debe retornar información del servicio."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["servicio"] == "Rivera Assistant"
        assert data["estado"] == "activo"

    @pytest.mark.asyncio
    async def test_health_endpoint(self, client: AsyncClient) -> None:
        """El health check debe retornar estado saludable."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "saludable"
