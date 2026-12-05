import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.auth import get_current_owner
from app.core.db import get_db
from app.main import app
from app.services import storage


@pytest.fixture
def client_and_db():
    owner_id = uuid.uuid4()
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_owner] = lambda: owner_id
    try:
        yield TestClient(app), db, owner_id
    finally:
        app.dependency_overrides.clear()


def test_delete_candidate_removes_file_and_database_row(client_and_db, monkeypatch):
    client, db, owner_id = client_and_db
    candidate = MagicMock(owner_id=owner_id, file_path="owner/job/cv.docx")
    db.get.return_value = candidate
    remove = MagicMock()
    monkeypatch.setattr(storage, "delete_cv", remove)

    response = client.delete(f"/candidates/{uuid.uuid4()}")

    assert response.status_code == 204
    remove.assert_called_once_with(candidate.file_path)
    db.delete.assert_called_once_with(candidate)
    db.commit.assert_called_once()


def test_delete_job_removes_all_files_and_cascades_records(client_and_db, monkeypatch):
    client, db, owner_id = client_and_db
    job = MagicMock(owner_id=owner_id)
    candidates = [
        MagicMock(owner_id=owner_id, file_path="owner/job/a.pdf"),
        MagicMock(owner_id=owner_id, file_path="owner/job/b.docx"),
    ]
    db.get.return_value = job
    db.scalars.return_value.all.return_value = candidates
    remove = MagicMock()
    monkeypatch.setattr(storage, "delete_cv", remove)

    response = client.delete(f"/jobs/{uuid.uuid4()}")

    assert response.status_code == 204
    assert [call.args[0] for call in remove.call_args_list] == [c.file_path for c in candidates]
    db.delete.assert_called_once_with(job)
    db.commit.assert_called_once()


def test_delete_keeps_database_row_if_storage_removal_fails(client_and_db, monkeypatch):
    client, db, owner_id = client_and_db
    candidate = MagicMock(owner_id=owner_id, file_path="owner/job/cv.pdf")
    db.get.return_value = candidate
    monkeypatch.setattr(storage, "delete_cv", MagicMock(side_effect=RuntimeError("storage down")))

    response = client.delete(f"/candidates/{uuid.uuid4()}")

    assert response.status_code == 502
    db.rollback.assert_called_once()
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_delete_hides_another_owners_candidate(client_and_db, monkeypatch):
    client, db, _ = client_and_db
    db.get.return_value = MagicMock(owner_id=uuid.uuid4())
    remove = MagicMock()
    monkeypatch.setattr(storage, "delete_cv", remove)

    response = client.delete(f"/candidates/{uuid.uuid4()}")

    assert response.status_code == 404
    remove.assert_not_called()
    db.delete.assert_not_called()
