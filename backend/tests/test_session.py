import pytest

from app.auth.session import SessionSerializer


def test_round_trip_user_id() -> None:
    s = SessionSerializer(secret="a" * 32)
    token = s.serialize({"uid": "0190..."})
    assert s.deserialize(token) == {"uid": "0190..."}


def test_tampered_token_fails() -> None:
    s = SessionSerializer(secret="a" * 32)
    token = s.serialize({"uid": "0190..."}) + "x"
    with pytest.raises(ValueError):
        s.deserialize(token)
