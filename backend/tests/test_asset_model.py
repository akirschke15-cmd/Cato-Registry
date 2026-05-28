from app.models.asset import Asset
from app.models.enums import AssetType, Category, SourceKind
from app.models.user import User


def _make_user(db_session) -> User:
    u = User(handle="t", display_name="T", github_id=1, github_login="t", av="T", color="x")
    db_session.add(u)
    db_session.commit()
    return u


def test_asset_persists(db_session) -> None:
    u = _make_user(db_session)
    a = Asset(
        slug="policy-brief-drafter",
        name="policy-brief-drafter",
        title="Policy Brief Drafter",
        summary="Drafts a policy brief.",
        description_markdown="# Policy Brief Drafter",
        category=Category.CLAUDE_CODE,
        type=AssetType.SKILL,
        tags=["writing", "policy"],
        author_id=u.id,
        version="1.0.0",
        license="MIT",
        language=["Markdown"],
        github="cato-org/policy-brief-drafter",
        source=SourceKind.GITHUB,
        size="1 file · 12 KB",
        install={"cli": {"cmd": "claude plugin install cato-org/policy-brief-drafter"}},
        sparkline=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        featured=True,
    )
    db_session.add(a)
    db_session.commit()
    db_session.refresh(a)
    assert a.id is not None
    assert a.tags == ["writing", "policy"]
    assert a.install["cli"]["cmd"].startswith("claude plugin install")
