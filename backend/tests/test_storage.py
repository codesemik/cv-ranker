import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.auth import get_current_owner
from app.core.db import get_db
from app.main import app
from app.services import storage


def test_check_configured_fails_with_clear_message_when_key_is_empty(monkeypatch):
    monkeypatch.setattr(settings, "supabase_service_key", "")
    with pytest.raises(storage.StorageNotConfigured, match="SUPABASE_SERVICE_KEY"):
        storage.check_configured()


def test_upload_returns_503_instead_of_marking_every_file_failed(monkeypatch):
    # Anahtar boşken eskiden 201 + "hepsi failed" dönüyordu; artık net bir ayar hatası dönmeli.
    monkeypatch.setattr(settings, "supabase_service_key", "")
    owner_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
    job = MagicMock(owner_id=owner_id)
    db = MagicMock()
    db.get.return_value = job
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_owner] = lambda: owner_id
    try:
        r = TestClient(app).post(
            f"/jobs/{uuid.uuid4()}/candidates",
            files=[("files", ("a.pdf", b"x", "application/pdf"))],
        )
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 503
    assert "SUPABASE_SERVICE_KEY" in r.json()["detail"]


def test_bucket_creation_is_retried_after_a_failure(monkeypatch):
    # Eski kod (lru_cache) ilk başarısızlığı sonsuza dek hatırlıyordu.
    calls = {"create": 0}

    def create_bucket(*a, **k):
        calls["create"] += 1
        if calls["create"] == 1:
            raise RuntimeError("Supabase henüz hazır değil")

    fake = MagicMock()
    fake.storage.get_bucket.side_effect = RuntimeError("yok")
    fake.storage.create_bucket.side_effect = create_bucket
    monkeypatch.setattr(storage, "_client", lambda: fake)
    monkeypatch.setattr(storage, "_bucket_ready", False)

    with pytest.raises(RuntimeError):
        storage._ensure_bucket()
    storage._ensure_bucket()  # ikinci denemede yeniden dener ve başarır
    assert calls["create"] == 2
    storage._ensure_bucket()  # artık önbellekte; üçüncü kez oluşturmaya çalışmaz
    assert calls["create"] == 2


def test_invalid_jws_error_gets_an_actionable_hint(monkeypatch):
    fake = MagicMock()
    fake.storage.from_.return_value.upload.side_effect = Exception(
        "{'statusCode': 403, 'error': Unauthorized, 'message': Invalid Compact JWS}"
    )
    monkeypatch.setattr(storage, "_client", lambda: fake)
    monkeypatch.setattr(storage, "_bucket_ready", True)
    with pytest.raises(RuntimeError, match="service_role"):
        storage.upload_cv("a/b.pdf", b"x", "application/pdf")
