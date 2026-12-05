"""Regenerate the small, fully fictional DOCX CV set using only Python's stdlib."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape


ROOT = Path(__file__).parent
CANDIDATES = {
    "SYN-001": """Ad Soyad: Demo Aday 001
E-posta: aday001@example.invalid
Özet: Dört yıllık backend yazılım geliştirme deneyimi. Python ile servis tasarımı ve üretim sistemleri.
Deneyim: Üç yıl Python, FastAPI ve Django servisleri geliştirdim. PostgreSQL şema tasarımı, sorgu optimizasyonu, Redis kuyrukları, Docker dağıtımı ve kod inceleme süreçlerini yönettim.
Projeler: Ödeme API'sinde idempotency ve audit log ekledim. API testi ve entegrasyon testlerini CI hattına bağladım.
Eğitim: Bilgisayar Mühendisliği lisans.
Teknik: Python, FastAPI, PostgreSQL, Redis, Docker, pytest, GitHub Actions, REST, OpenAPI.
""",
    "SYN-002": """Ad Soyad: Demo Aday 002
E-posta: aday002@example.invalid
Özet: Üç yıl ürün ekibinde Python backend geliştiricisi.
Deneyim: Django ile REST API'ler geliştirdim; son bir yılda FastAPI servislerine katkı sağladım. PostgreSQL migration'ları, ORM sorguları, Celery görevleri ve code review yaptım.
Projeler: Eski bir endpoint grubunu sürümlü API'ye taşıdım ve pytest ile regresyon testleri yazdım. Docker tabanlı geliştirme ortamı kullandım.
Eğitim: Bilgisayar Programcılığı ön lisans.
Teknik: Python, Django, FastAPI, PostgreSQL, Celery, Docker, pytest, REST.
""",
    "SYN-003": """Ad Soyad: Demo Aday 003
E-posta: aday003@example.invalid
Özet: İki yıl Python geliştiriciliği; bir yıl staj, bir yıl küçük ürün ekibi.
Deneyim: Flask ile iç araçlar geliştirdim. REST endpoint'leri, SQL sorguları ve temel yetkilendirme üzerinde çalıştım.
Projeler: FastAPI ve PostgreSQL ile kişisel envanter servisi; Docker Compose ve otomatik testler.
Eğitim: Yazılım Mühendisliği lisans.
Teknik: Python, Flask, FastAPI, PostgreSQL, SQLAlchemy, Docker, unittest, REST.
""",
    "SYN-004": """Ad Soyad: Demo Aday 004
E-posta: aday004@example.invalid
Özet: Dört yıl Java backend geliştirme; Python deneyimi sınırlı.
Deneyim: Spring Boot ve PostgreSQL ile kurumsal API'ler geliştirdim. Servisler arası iletişim, transaction yönetimi ve üretim hatası incelemesi yaptım.
Projeler: Java servisleri için entegrasyon testi ve Docker imajları hazırladım. Python ile bir otomasyon betiği yazdım; profesyonel Python backend deneyimim yok.
Eğitim: Bilgisayar Mühendisliği lisans.
Teknik: Java, Spring Boot, PostgreSQL, Docker, JUnit, REST, temel Python.
""",
    "SYN-005": """Ad Soyad: Demo Aday 005
E-posta: aday005@example.invalid
Özet: Üç yıl QA otomasyonu, Python test betikleri ve API kalite kontrolü.
Deneyim: pytest ve Playwright ile otomasyon geliştirdim. Postman koleksiyonları, SQL ile test verisi kontrolü ve CI test raporları hazırladım.
Projeler: Bir Python yardımcı servisine küçük hata düzeltmeleri yaptım; backend servis sahipliği veya API tasarım sorumluluğum olmadı.
Eğitim: Yönetim Bilişim Sistemleri lisans.
Teknik: Python, pytest, Playwright, SQL, PostgreSQL temelleri, GitHub Actions, REST testleri.
""",
    "SYN-006": """Ad Soyad: Demo Aday 006
E-posta: aday006@example.invalid
Özet: Eğitim programını yeni bitirmiş, profesyonel backend deneyimi olmayan aday.
Deneyim: İş deneyimi yok. Takım projesinde görev takibi ve temel Git akışı kullandım.
Projeler: FastAPI ile CRUD görev listesi; SQLite, temel Pydantic şemaları ve birkaç manuel kontrol. Dağıtım, PostgreSQL ve otomatik test deneyimim yok.
Eğitim: Bilgisayar Programcılığı ön lisans, yeni mezun.
Teknik: Python temelleri, FastAPI temelleri, SQLite, Git.
""",
}


def _paragraph(text: str) -> str:
    return (
        "<w:p><w:r><w:t xml:space=\"preserve\">"
        + escape(text)
        + "</w:t></w:r></w:p>"
    )


def _write_docx(path: Path, text: str) -> None:
    paragraphs = "".join(_paragraph(line) for line in text.strip().splitlines())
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
    package_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    with ZipFile(path, "w", ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", package_rels)
        docx.writestr("word/document.xml", document)


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    for candidate_id, content in CANDIDATES.items():
        _write_docx(ROOT / f"{candidate_id}.docx", content)
    print(f"{len(CANDIDATES)} sentetik CV yazıldı: {ROOT}")


if __name__ == "__main__":
    main()
