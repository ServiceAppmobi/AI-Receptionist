from typing import Any
import httpx

from app.config import settings


class ServiceAppBackend:
    """Thin adapter to the existing ServiceApp backend.

    Endpoints are deliberately configurable: this repository does not yet
    contain the authoritative backend route contract for receptionist bookings.
    No booking is reported as confirmed unless the backend returns confirmed=true.
    """

    @property
    def configured(self) -> bool:
        return bool(settings.serviceapp_api_base_url and settings.serviceapp_receptionist_token)

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeError("ServiceApp backend integration is not configured")
        url = settings.serviceapp_api_base_url.rstrip("/") + "/" + path.lstrip("/")
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {settings.serviceapp_receptionist_token}"},
            )
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, dict) else {}

    async def resolve_provider(self, phone_number: str) -> dict[str, Any]:
        return await self._post(settings.serviceapp_provider_lookup_path, {"phoneNumber": phone_number})

    async def check_availability(self, request: dict[str, Any]) -> dict[str, Any]:
        return await self._post(settings.serviceapp_availability_path, request)

    async def create_booking(self, request: dict[str, Any]) -> dict[str, Any]:
        return await self._post(settings.serviceapp_booking_path, request)

    async def log_call(self, request: dict[str, Any]) -> dict[str, Any]:
        return await self._post(settings.serviceapp_call_log_path, request)


backend = ServiceAppBackend()
