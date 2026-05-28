def test_types_returns_12(client) -> None:
    r = client.get("/api/meta/types")
    assert r.status_code == 200
    assert len(r.json()) == 12
    keys = {t["key"] for t in r.json()}
    assert {
        "skill",
        "subagent",
        "mcp",
        "slash",
        "hook",
        "plugin",
        "script",
        "library",
        "webapp",
        "prompt",
        "workflow",
        "dataset",
    } == keys


def test_categories_returns_2(client) -> None:
    r = client.get("/api/meta/categories")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_tags_returns_sorted_with_counts(client, db_session) -> None:
    from app.data.seed_fixtures import seed

    seed(db_session)
    r = client.get("/api/tags")
    body = r.json()
    assert r.status_code == 200
    assert all("tag" in t and "count" in t for t in body)
    counts = [t["count"] for t in body]
    assert counts == sorted(counts, reverse=True)
