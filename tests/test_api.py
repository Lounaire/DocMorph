from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pages_and_health():
    assert client.get("/").status_code == 200
    assert client.get("/workspace").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/api/themes").json()["themes"][0]["id"] == "paper"


def test_preview_and_errors():
    response = client.post("/api/preview", json={"markdown": "# Привет\n\n**жирный**"})
    assert response.status_code == 200 and "жирный" in response.json()["html"]
    assert response.json()["css"] and response.headers["cache-control"] == "no-store"
    for payload, status, code in [
        ({"markdown": " "}, 400, "empty_document"),
        ({"markdown": "x" * 1000001}, 413, "document_too_large"),
        ({"markdown": "x", "options": {"page_size": "A5"}}, 422, "validation_error"),
        ({"markdown": "x", "options": {"theme": "other"}}, 404, "theme_not_found"),
    ]:
        response = client.post("/api/preview", json=payload)
        assert response.status_code == status
        assert response.json()["error"]["code"] == code
        assert (
            response.headers["x-request-id"] == response.json()["error"]["request_id"]
        )


def test_convert():
    response = client.post("/api/convert", json={"markdown": "# Привет\n\nТекст"})
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")
    assert "filename*=" in response.headers["content-disposition"]


def test_five_themes_and_validation():
    assert {theme["id"] for theme in client.get("/api/themes").json()["themes"]} == {
        "paper",
        "modern",
        "academic",
        "minimal",
        "dark",
    }
    for options in (
        {"font_size_pt": 19},
        {"margins": {"top": 4}},
        {"line_height": 2.3},
    ):
        assert (
            client.post(
                "/api/preview", json={"markdown": "# Тест", "options": options}
            ).status_code
            == 422
        )
    response = client.post(
        "/api/preview",
        json={
            "markdown": "# Тест\n\n## Раздел",
            "options": {"toc": True, "theme": "modern"},
        },
    )
    assert "Раздел" in response.json()["toc_html"]


def test_unicode_document_limit_counts_utf8_bytes():
    import json

    text = "я" * 200000
    response = client.post(
        "/api/preview",
        content=json.dumps({"markdown": text}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 200
    assert (
        client.post("/api/preview", json={"markdown": "я" * 500001}).status_code == 413
    )


def test_render_failure_does_not_log_document(monkeypatch, caplog):
    from app.routers import api

    secret = "private-content-unique-491"

    def fail(*args, **kwargs):
        raise ValueError(secret)

    monkeypatch.setattr(api, "render_pdf", fail)
    response = client.post("/api/convert", json={"markdown": secret})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "render_failed"
    assert response.headers["x-request-id"] in caplog.text
    assert secret not in caplog.text and secret not in response.text
