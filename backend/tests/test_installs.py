from app.data.seed_fixtures import seed


def test_install_increments_count(client, db_session) -> None:
    seed(db_session)
    r = client.post("/api/installs/policy-brief-drafter", json={"method": "cli"})
    assert r.status_code == 202

    detail = client.get("/api/assets/policy-brief-drafter").json()
    assert detail["installs30"] >= 1


def test_install_rejects_unknown_slug(client) -> None:
    r = client.post("/api/installs/nope", json={"method": "cli"})
    assert r.status_code == 404
