from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.install_event import InstallEvent


def record_install(session: Session, asset_id: UUID, anon_token: str) -> None:
    session.add(
        InstallEvent(asset_id=asset_id, anon_token=anon_token, occurred_at=datetime.now(UTC))
    )
    session.commit()
