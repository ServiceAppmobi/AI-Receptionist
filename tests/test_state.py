import pytest
from app.state import decode_state, encode_state


def test_encrypted_state_round_trip():
    original = {"call_sid": "CA123", "turns": [{"role": "user", "content": "Olá"}], "customer": {"phone": "+5511999999999"}}
    token = encode_state(original)
    assert "5511999999999" not in token
    assert decode_state(token) == original


def test_missing_state_starts_empty():
    assert decode_state(None) == {"turns": [], "customer": {}}


def test_tampered_state_is_rejected():
    token = encode_state({"call_sid": "CA123"})
    replacement = "A" if token[10] != "A" else "B"
    tampered = token[:10] + replacement + token[11:]
    with pytest.raises(ValueError):
        decode_state(tampered)
