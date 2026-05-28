from datetime import UTC, datetime, timedelta

from app.data.seed_fixtures import seed
from app.models.install_event import InstallEvent
from app.repositories.assets import AssetFilter, get_asset_by_slug, list_assets


def test_list_filters_by_type(db_session) -> None:
    seed(db_session)
    items, total = list_assets(db_session, AssetFilter(types=["skill"]))
    assert total >= 1
    assert all(a.type == "skill" for a in items)


def test_list_search_matches_summary(db_session) -> None:
    seed(db_session)
    items, _total = list_assets(db_session, AssetFilter(query="policy brief"))
    slugs = {a.slug for a in items}
    assert "policy-brief-drafter" in slugs


def test_get_includes_install_counts(db_session) -> None:
    seed(db_session)
    a = get_asset_by_slug(db_session, "policy-brief-drafter")
    assert a is not None
    db_session.add(InstallEvent(asset_id=a.id, anon_token="t1", occurred_at=datetime.now(UTC)))
    db_session.add(
        InstallEvent(
            asset_id=a.id, anon_token="t2", occurred_at=datetime.now(UTC) - timedelta(days=60)
        )
    )
    db_session.commit()
    a2 = get_asset_by_slug(db_session, "policy-brief-drafter")
    assert a2 is not None
    assert a2.installs_30d == 1
    assert a2.installs_all == 2
