"""Exercise one synthetic CV through local DB, Storage, Celery, embeddings, Gemini and deletion.

Run from the repo root after local Supabase and `docker compose up -d` are running:
`docker compose exec backend python scripts/local_e2e.py`
This performs one real Gemini scoring request, then deletes the synthetic job and file.
"""
import csv
from io import StringIO, BytesIO
from pathlib import Path
import sys
import time
import uuid
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.core.auth import get_current_owner
from app.main import app


def sample_docx() -> bytes:
    lines = [
        "Ad Soyad: E2E Demo Aday",
        "E-posta: e2e-aday@example.invalid",
        "Üç yıllık Python backend deneyimi.",
        "FastAPI REST servisleri, PostgreSQL şemaları, pytest ve Docker kullandım.",
        "Üretim ortamında API bakımı ve kod inceleme deneyimim var.",
    ]
    paragraphs = "".join(
        "<w:p><w:r><w:t xml:space=\"preserve\">" + escape(line) + "</w:t></w:r></w:p>"
        for line in lines
    )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paragraphs}<w:sectPr/></w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    relationships = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    result = BytesIO()
    with ZipFile(result, "w", ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", relationships)
        docx.writestr("word/document.xml", document)
    return result.getvalue()


def wait_for_run(client: TestClient, run: dict, timeout_s: int = 300) -> dict:
    deadline = time.monotonic() + timeout_s
    while run["status"] in {"pending", "running"}:
        if time.monotonic() > deadline:
            raise TimeoutError(f"İşleme {timeout_s} saniyede tamamlanmadı")
        time.sleep(2)
        response = client.get(f"/runs/{run['id']}")
        response.raise_for_status()
        run = response.json()
    return run


def main() -> None:
    owner_id = uuid.uuid4()
    app.dependency_overrides[get_current_owner] = lambda: owner_id
    job_id = None
    client = TestClient(app)
    try:
        created = client.post(
            "/jobs",
            json={
                "title": "LOCAL E2E SENTETİK TEST",
                "description": "Yalnızca sentetik CV ile yerel uçtan uca doğrulama.",
                "criteria": [],
            },
        )
        created.raise_for_status()
        job_id = created.json()["id"]
        print("OK: ilan oluşturuldu")

        uploaded = client.post(
            f"/jobs/{job_id}/candidates",
            files=[("files", ("E2E-SYNTHETIC.docx", sample_docx(),
                               "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
        )
        uploaded.raise_for_status()
        parse_run = wait_for_run(client, uploaded.json()["run"])
        if parse_run["status"] != "done" or parse_run["completed"] != 1:
            raise RuntimeError(f"Metin çıkarma başarısız: {parse_run['status']}")
        candidate_id = uploaded.json()["candidates"][0]["id"]
        candidate = client.get(f"/candidates/{candidate_id}")
        candidate.raise_for_status()
        parsed_text = candidate.json().get("raw_text") or ""
        if "FastAPI" not in parsed_text or "e2e-aday@example.invalid" not in parsed_text:
            raise RuntimeError("DOCX metin çıkarımı beklenen içeriği döndürmedi")
        print("OK: Storage yükleme, Celery metin çıkarma ve DB kaydı tamamlandı")

        criteria = [
            {"name": "Python backend", "description": "Python ile servis geliştirme", "weight": 5, "required": False},
            {"name": "REST API", "description": "API tasarımı ve bakımı", "weight": 4, "required": False},
            {"name": "SQL ve test", "description": "PostgreSQL ve otomatik test", "weight": 3, "required": False},
        ]
        updated = client.put(f"/jobs/{job_id}/criteria", json=criteria)
        updated.raise_for_status()

        run_response = client.post(f"/jobs/{job_id}/score")
        run_response.raise_for_status()
        score_run = wait_for_run(client, run_response.json())
        if score_run["status"] != "done" or score_run["completed"] != 1:
            raise RuntimeError(f"Puanlama başarısız: {score_run['status']}")
        ranking = client.get(f"/jobs/{job_id}/ranking")
        ranking.raise_for_status()
        if len(ranking.json()) != 1:
            raise RuntimeError("Sıralamada sentetik aday bulunamadı")
        print("OK: Gemini puanlama ve sıralama tamamlandı")

        export = client.get(f"/jobs/{job_id}/ranking.csv")
        export.raise_for_status()
        rows = list(csv.DictReader(StringIO(export.text.lstrip("\ufeff"))))
        if len(rows) != 1 or rows[0]["filename"] != "E2E-SYNTHETIC.docx":
            raise RuntimeError("CSV sıralama çıktısıyla eşleşmedi")
        print("OK: CSV dışa aktarma tamamlandı")

        deleted = client.delete(f"/jobs/{job_id}")
        deleted.raise_for_status()
        job_id = None
        print("OK: test ilanı, CV dosyası ve ilişkili kayıtlar silindi")
    finally:
        if job_id:
            try:
                client.delete(f"/jobs/{job_id}")
            except Exception as exc:  # best effort cleanup; keep the first failure visible
                print(f"UYARI: test verisi otomatik silinemedi: {type(exc).__name__}")
        app.dependency_overrides.clear()
        client.close()


if __name__ == "__main__":
    main()
