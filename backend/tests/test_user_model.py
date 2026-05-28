from app.models.enums import UserRole
from app.models.user import User


def test_user_defaults(db_session) -> None:
    u = User(
        handle="alex",
        display_name="Alex Rutland",
        github_id=12345,
        github_login="arutland",
        av="AR",
        color="oklch(0.45 0.08 30)",
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    assert u.role is UserRole.PUBLISHER
    assert u.created_at is not None
    assert u.id is not None
