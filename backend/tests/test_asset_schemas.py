from app.data.seed_fixtures import seed
from app.schemas.asset import AssetOut, AssetSummaryOut


def test_asset_out_renders_camelcase_install_counts(db_session) -> None:
    seed(db_session)
    from app.models.asset import Asset

    a = db_session.query(Asset).filter_by(slug="policy-brief-drafter").one()
    # The repository will hydrate these counts; for the schema test we attach manually.
    a.installs_30d = 217  # type: ignore[attr-defined]
    a.installs_all = 1842  # type: ignore[attr-defined]
    out = AssetOut.model_validate(a)
    payload = out.model_dump(by_alias=True)
    assert payload["installs30"] == 217
    assert payload["installsAll"] == 1842
    assert payload["readme"].startswith("# Policy Brief Drafter")
    assert payload["author"]["name"] == "Sarah Greene"


def test_summary_out_is_lighter() -> None:
    fields = AssetSummaryOut.model_fields.keys()
    assert "description_markdown" not in fields
