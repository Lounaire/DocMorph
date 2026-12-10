from app.rate_limit import RateLimiter


def test_limit_is_per_client_and_path_and_resets():
    limiter = RateLimiter()
    assert limiter.allow("a", "/preview", 2, now=0)
    assert limiter.allow("a", "/preview", 2, now=1)
    assert not limiter.allow("a", "/preview", 2, now=2)
    assert limiter.allow("b", "/preview", 2, now=2)
    assert limiter.allow("a", "/convert", 2, now=2)
    assert limiter.allow("a", "/preview", 2, now=60)


def test_api_returns_structured_rate_limit(monkeypatch):
    from fastapi.testclient import TestClient

    import app.main
    from app.main import create_app

    monkeypatch.setattr(app.main, "RATE_LIMIT_PREVIEW", 1)
    client = TestClient(create_app())
    assert client.post("/api/preview", json={"markdown": "# Привет"}).status_code == 200
    response = client.post("/api/preview", json={"markdown": "# Привет"})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"
    assert response.headers["retry-after"] == "60"
    assert response.headers["x-request-id"] == response.json()["error"]["request_id"]
