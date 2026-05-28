from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def list_users(session: Session) -> list[User]:
    return list(session.scalars(select(User).order_by(User.handle.asc())).all())


def get_user_by_handle(session: Session, handle: str) -> User | None:
    return session.scalar(select(User).where(User.handle == handle))
