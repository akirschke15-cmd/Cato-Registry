from app.data.seed_fixtures import seed


def test_home_stats_shape(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/stats/home")
    assert r.status_code == 200
    body = r.json()
    assert "totals" in body
    assert body["totals"]["assets"] == 24
    assert body["totals"]["publishers"] == 10
    assert len(body["featured"]) >= 1
    assert len(body["recent"]) >= 1
    assert len(body["top_contributors"]) >= 1
