from app.data.seed_fixtures import seed


def test_authors_list(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/authors")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 10
    handles = {a["handle"] for a in body}
    assert "sgreene" in handles


def test_author_detail(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/authors/sgreene")
    assert r.status_code == 200
    body = r.json()
    assert body["handle"] == "sgreene"
    assert body["assets_published_count"] >= 1


def test_author_detail_404_for_unknown_handle(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/authors/no-such-handle-xyz")
    assert r.status_code == 404
