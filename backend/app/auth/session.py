from typing import Any

from itsdangerous import BadSignature, TimestampSigner
from itsdangerous.serializer import Serializer


class SessionSerializer:
    def __init__(self, secret: str, max_age_seconds: int = 60 * 60 * 24 * 30) -> None:
        self._signer = TimestampSigner(secret)
        self._serializer = Serializer(secret)
        self._max_age = max_age_seconds

    def serialize(self, data: dict[str, Any]) -> str:
        raw = self._serializer.dumps(data)
        return self._signer.sign(raw.encode()).decode()

    def deserialize(self, token: str) -> dict[str, Any]:
        try:
            raw = self._signer.unsign(token, max_age=self._max_age).decode()
            result: dict[str, Any] = self._serializer.loads(raw)
            return result
        except BadSignature as e:
            raise ValueError("bad signature") from e
