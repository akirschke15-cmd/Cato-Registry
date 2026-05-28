from sqlalchemy.orm import Session

from app.models.user import User


def list_users(session: Session) -> list[User]:
    return list(session.query(User).order_by(User.handle.asc()).all())


def get_user_by_handle(session: Session, handle: str) -> User | None:
    return session.query(User).filter_by(handle=handle).one_or_none()
