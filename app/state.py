import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


STATE_MAX_AGE_SECONDS = 6 * 60 * 60
_key = base64.urlsafe_b64encode(hashlib.sha256(settings.state_signing_secret.encode("utf-8")).digest())
_cipher = Fernet(_key)


def encode_state(state: dict[str, Any]) -> str:
    payload = json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _cipher.encrypt(payload).decode("ascii")


def decode_state(token: str | None) -> dict[str, Any]:
    if not token:
        return {"turns": [], "customer": {}}
    try:
        payload = _cipher.decrypt(token.encode("ascii"), ttl=STATE_MAX_AGE_SECONDS)
        value = json.loads(payload.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Invalid call state")
        value.setdefault("turns", [])
        value.setdefault("customer", {})
        return value
    except (InvalidToken, ValueError, TypeError, UnicodeError, json.JSONDecodeError):
        raise ValueError("Invalid or expired call state token")
