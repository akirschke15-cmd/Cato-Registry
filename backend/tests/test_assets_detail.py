from app.data.seed_fixtures import seed


def test_detail_includes_readme_and_install(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets/policy-brief-drafter")
    assert r.status_code == 200
    body = r.json()
    assert body["slug"] == "policy-brief-drafter"
    assert body["readme"].startswith("# Policy Brief Drafter")
    assert "cli" in body["install"]


def test_detail_404_for_unknown(client) -> None:
    r = client.get("/api/assets/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == 404
