from typing import Any
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import settings


_serializer = URLSafeTimedSerializer(settings.state_signing_secret, salt="serviceapp-ai-receptionist-v1")
STATE_MAX_AGE_SECONDS = 6 * 60 * 60


def encode_state(state: dict[str, Any]) -> str:
    return _serializer.dumps(state)


def decode_state(token: str | None) -> dict[str, Any]:
    if not token:
        return {"turns": [], "customer": {}}
    try:
        value = _serializer.loads(token, max_age=STATE_MAX_AGE_SECONDS)
        if not isinstance(value, dict):
            raise ValueError("Invalid call state")
        value.setdefault("turns", [])
        value.setdefault("customer", {})
        return value
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        raise ValueError("Invalid or expired call state token")
