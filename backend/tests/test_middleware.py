from fastapi.testclient import TestClient


def test_request_id_header_present(client: TestClient) -> None:
    r = client.get("/api/health")
    assert "X-Request-ID" in r.headers
    assert len(r.headers["X-Request-ID"]) > 0


def test_request_id_forwarded_when_provided(client: TestClient) -> None:
    custom_id = "my-trace-id-abc123"
    r = client.get("/api/health", headers={"X-Request-ID": custom_id})
    assert r.headers["X-Request-ID"] == custom_id


def test_request_id_generated_when_absent(client: TestClient) -> None:
    # Two separate requests should get different auto-generated IDs.
    r1 = client.get("/api/health")
    r2 = client.get("/api/health")
    assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]
