from fastapi.testclient import TestClient

from app.main import app


def test_openapi_lists_new_routes():
    paths = TestClient(app).get("/openapi.json").json()["paths"]
    assert "/jobs" in paths
    assert "/jobs/{job_id}/candidates" in paths
    assert "/candidates/{candidate_id}" in paths


def test_cors_allows_frontend_origin():
    r = TestClient(app).options(
        "/jobs",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_upload_accepts_multipart_files():
    # Gerçek veritabanı yok: sahte oturumla yalnızca "dosyalar doğru okunuyor mu" bakıyoruz.
    # İlan bulunamayınca 404 dönmesi, istek gövdesinin 422 vermeden çözüldüğünü gösterir.
    from unittest.mock import MagicMock

    from app.core.db import get_db
    from app.core.auth import get_current_owner
    import uuid

    db = MagicMock()
    db.get.return_value = None
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_owner] = lambda: uuid.UUID("00000000-0000-0000-0000-000000000001")
    try:
        r = TestClient(app).post(
            "/jobs/00000000-0000-0000-0000-000000000009/candidates",
            files=[("files", ("a.pdf", b"x", "application/pdf"))],
        )
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 404
