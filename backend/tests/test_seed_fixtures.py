from sqlalchemy.orm import Session

from app.data.seed_fixtures import seed
from app.models.asset import Asset
from app.models.user import User


def test_seed_is_idempotent(db_session: Session) -> None:
    seed(db_session)
    users_first = db_session.query(User).count()
    assets_first = db_session.query(Asset).count()
    assert users_first == 10
    assert assets_first == 24

    seed(db_session)  # second run should not duplicate
    assert db_session.query(User).count() == users_first
    assert db_session.query(Asset).count() == assets_first


def test_seed_links_authors(db_session: Session) -> None:
    seed(db_session)
    a = db_session.query(Asset).filter_by(slug="policy-brief-drafter").one()
    assert a.author.handle == "sgreene"
    assert a.tags == ["writing", "policy", "research", "drafting"]
