from app.data.seed_fixtures import seed


def test_list_returns_paged_envelope(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?limit=10")
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"items", "total", "limit", "offset"}
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert body["total"] == 24
    assert len(body["items"]) == 10
    item = body["items"][0]
    # Frontend expects camelCase install counts and a nested author.
    assert "installs30" in item
    assert "name" in item["author"]


def test_list_filters_by_type(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?type=skill")
    body = r.json()
    assert all(it["type"] == "skill" for it in body["items"])


def test_list_search_finds_match(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?q=campaign+finance")
    body = r.json()
    assert any(it["slug"] == "campaign-finance-explorer" for it in body["items"])


def test_list_sort_installs_orders_desc(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?sort=installs&limit=5")
    body = r.json()
    counts = [it["installs30"] for it in body["items"]]
    assert counts == sorted(counts, reverse=True)


def test_list_sort_updated_orders_desc(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?sort=updated&limit=10")
    assert r.status_code == 200
    body = r.json()
    updated_ats = [it["updated_at"] for it in body["items"]]
    assert updated_ats == sorted(updated_ats, reverse=True)
