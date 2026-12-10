import pytest
from app.state import decode_state, encode_state


def test_signed_state_round_trip():
    original = {"call_sid": "CA123", "turns": [{"role": "user", "content": "Olá"}], "customer": {"phone": "+5511999999999"}}
    assert decode_state(encode_state(original)) == original


def test_missing_state_starts_empty():
    assert decode_state(None) == {"turns": [], "customer": {}}


def test_tampered_state_is_rejected():
    token = encode_state({"call_sid": "CA123"})
    with pytest.raises(ValueError):
        decode_state(token + "tampered")
