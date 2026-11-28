# CV Ranker: Proje İlerleme Dosyası

> Son güncelleme: 27 Kasım 2026
> Durum: **Aşama 1: şema ve migration yazıldı, yerelde uygulanıp doğrulanacak**

---

## 1. Proje Özeti

**Problem:** Bir İK uzmanının önünde 800 CV var. Hepsini elle incelemek en iyi senaryoda yaklaşık 1 hafta sürüyor.

**Çözüm:** İK uzmanı iş ilanını ve kriterleri girer, CV'leri toplu yükler. Sistem her CV'yi AI destekli olarak puanlar, gerekçesiyle birlikte sıralı bir liste sunar.

**Hedef:** GitHub deposunda portfolyo projesi olarak sergilemek ve iş bulmak için kullanmak.

**Temel ilke:** Sistem karar vermez, **sıralama önerir**. Son karar her zaman insandadır.

---

## 2. Temel Akış

1. İK uzmanı iş ilanını girer ve kriterleri belirler (zorunlu şartlar, tercih edilenler, ağırlıklar).
2. Toplu CV yükler (PDF/DOCX, ~800 adet).
3. Sistem CV'leri metne çevirir ve yapılandırılmış veriye dönüştürür (deneyim yılı, beceriler, eğitim vb.).
4. Her CV'ye puan ve **gerekçe** üretilir.
5. Sıralı tablo çıkar: filtreleme, CV'leri yan yana görme, CSV'ye aktarma.

---

## 3. Puanlama Yaklaşımı (Hibrit)

Tek bir "0-100 puan ver" prompt'u tutarsız sonuç verir. Bunun yerine üç katmanlı yaklaşım kullanılacak:

|Katman|Yöntem|Amaç|
|---|---|---|
|1|**Sert filtreler** (kural bazlı)|Zorunlu şartı sağlamayanları ele (ör. "en az 3 yıl Python")|
|2|**Embedding benzerliği**|İlan ile CV arasındaki anlamsal yakınlıkla hızlı ve ucuz ön sıralama|
|3|**LLM rubrik puanlaması**|Her kriter için ayrı puan (ör. 0-5) ve kısa gerekçe; çıktı JSON, **toplam puanı kod hesaplar**|

Her puanın yanında "neden bu puanı aldı" açıklaması bulunacak.

---

## 4. Kesinleşen Teknoloji Yığını

|Katman|Seçim|Not|
|---|---|---|
|Backend|Python + FastAPI|Kullanıcı seçimi|
|Frontend|Next.js + Tailwind + shadcn/ui|Kullanıcı seçimi|
|Veritabanı|Supabase (PostgreSQL)|Önce yerel Supabase CLI ile, sonra bulut projesine taşınabilir|
|Vektör arama|pgvector (Supabase içinde)|Ek servis gerekmez|
|Kimlik doğrulama|Supabase Auth||
|Dosya depolama|Supabase Storage|CV dosyaları burada|
|ORM / migration|SQLAlchemy + Alembic||
|Arka plan işleri|Celery + Redis|800 CV'yi paralel ve hata toleranslı işlemek için|
|CV metin çıkarma|PyMuPDF + python-docx||
|Taranmış CV (OCR)|Claude PDF/görsel girişi|Tesseract kurulumu gerekmez|
|LLM|Claude Haiku (bilgi çıkarma) + Sonnet (puanlama)|Maliyet/kalite dengesi|
|Embedding|multilingual-e5 (sentence-transformers)|Türkçe destekli, yerelde çalışır, veri dışarı çıkmaz|
|Yapılandırılmış çıktı|Pydantic|Puanlama JSON'u doğrulanır|
|PII maskeleme|Presidio + özel Türkçe regex|TC kimlik no, telefon, e-posta, isim|
|Paketleme|Docker Compose|Backend, worker, Redis tek komutla kalkar|
|Canlı demo|Vercel (frontend) + Railway/Render (backend)|Ücretsiz katmanlar|
|Test|pytest + Playwright|Birkaç uçtan uca test|
|CI|GitHub Actions|Her push'ta testler çalışır|

---

## 5. Mimari

```
Next.js ──► FastAPI ──► Supabase Storage (CV dosyası)
                │
                └──► Redis kuyruğu ──► Celery worker
                                          │
                       metin çıkar → PII maskele → bilgi çıkar (Haiku)
                       → embedding → rubrik puanlama (Sonnet)
                                          │
                                          ▼
                              Supabase Postgres (puan + gerekçe)
```

---

## 6. Klasör Yapısı

```
cv-ranker/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route'ları
│   │   ├── core/         # ayarlar, veritabanı bağlantısı
│   │   ├── models/       # SQLAlchemy modelleri
│   │   ├── services/     # parser, masking, scoring, embedding
│   │   ├── workers/      # Celery görevleri
│   │   └── schemas/      # Pydantic şemaları
│   ├── tests/
│   └── alembic/
├── frontend/             # Next.js
├── eval/                 # değerlendirme betikleri + sentetik CV'ler
├── supabase/             # yerel Supabase ayarları (supabase init)
├── docker-compose.yml
├── progress.md
└── README.md
```

---

## 7. Veritabanı Tabloları (İlk Taslak)

|Tablo|İçerik|
|---|---|
|`jobs`|İlan, kriterler ve ağırlıklar|
|`candidates`|CV dosya yolu, ham metin, maskelenmiş metin, çıkarılan yapılandırılmış veri, embedding|
|`scores`|Aday, ilan, kriter bazlı puanlar, toplam puan, gerekçe|
|`processing_runs`|Toplu yükleme durumu (kaç CV bitti, kaç hata aldı)|

**Güvenlik:** Supabase Row Level Security (RLS) açılacak; her İK uzmanı yalnızca kendi CV'lerini görecek.

---

## 8. Etik ve Hukuk

- [ ] **KVKK/GDPR:** Veri saklama süresi, silme ve açık rıza mekanizması README'de ele alınacak.
- [ ] **Önyargı azaltma:** Puanlamadan önce isim, fotoğraf, cinsiyet, yaş, medeni durum gibi alanlar maskelenecek.
- [ ] **İnsan kontrolü:** Sistem sıralama önerir, karar vermez. (AB AI Yasası işe alım sistemlerini "yüksek riskli" sayar.)
- [ ] **Açıklanabilirlik:** Her puanın gerekçesi gösterilecek.

---

## 9. Geliştirme Ortamı

**İşletim sistemi:** Pop!_OS (Linux). WSL2 gerekmez, Docker doğrudan çalışır.

**IDE: VS Code** (Python + Next.js tek pencerede, ücretsiz). Yanına Claude Code eklenebilir.

**VS Code eklentileri:**

- Python, Pylance, Ruff
- ESLint, Prettier, Tailwind CSS IntelliSense
- Docker, GitLens
- Supabase
- REST Client veya Thunder Client

**IDE dışında kurulacak araçlar:**

|Araç|Amaç|Durum|
|---|---|---|
|Git|Sürüm kontrolü|Kurulu, depo başlatıldı|
|Docker Engine + Compose|Redis, backend ve worker|Kuruldu (apt deposu ile)|
|Supabase CLI|Yerel Supabase ve migration'lar|Kuruldu, `supabase start` çalışıyor|
|Python 3.12 + uv|Backend ve bağımlılık yönetimi|Backend şimdilik Docker içinde çalışıyor, yerel kurulum gerektiğinde|
|Node.js 20 LTS + pnpm|Next.js|Frontend aşamasında kurulacak|

---

## 10. Yol Haritası

### Aşama 0: Hazırlık

- [x] Proje fikri ve kapsam belirlendi
- [x] Puanlama yaklaşımı belirlendi
- [x] Teknoloji yığını kesinleşti
- [x] IDE seçildi (VS Code)
- [x] İşletim sistemi: Linux (Pop!_OS)
- [x] Git kuruldu, `git init` yapıldı
- [x] Docker kuruldu ve doğrulandı (`hello-world`)
- [x] Supabase CLI kuruldu, yerel Supabase ayağa kalktı
- [ ] Git kullanıcı adı/e-posta ayarlanacak, ilk commit atılacak
- [ ] GitHub deposu oluşturulacak (`gh auth login`, `gh repo create`)
- [ ] Anthropic API anahtarı alınacak (puanlama aşamasında gerekecek)
- [ ] Python 3.12 + uv ve Node.js + pnpm kurulacak (gerektiğinde)

### Aşama 1: MVP

- [x] Repo iskeleti oluşturuldu (FastAPI, Celery taslağı, Docker Compose, `/health`)
- [x] Yerel Supabase çalışıyor, `.env` dolduruldu
- [x] README ve `.env.example` sadeleştirildi
- [ ] `docker compose up -d` ile servislerin kalkması ve `curl localhost:8000/health` çıktısının `{"api":"ok","db":"ok","redis":"ok"}` olması doğrulanacak
- [ ] İlk commit
- [x] Veritabanı tabloları yazıldı (Alembic `0001` + pgvector + RLS), **yerelde `alembic upgrade head` ile doğrulanacak**
- [ ] CV yükleme ve metin çıkarma (PDF/DOCX)
- [ ] Puanlama servisi (rubrik + Pydantic)
- [ ] Sıralı tablo arayüzü

### Aşama 2: Sürüm 2

- [ ] Özelleştirilebilir kriter ve ağırlıklar
- [ ] Gerekçe gösterimi
- [ ] Celery + Redis ile toplu işleme
- [ ] Embedding ile ön sıralama
- [ ] Sert filtreler

### Aşama 3: Sürüm 3

- [ ] PII maskeleme
- [ ] Değerlendirme metrikleri
- [ ] CSV dışa aktarma
- [ ] Kullanıcı girişi (Supabase Auth) + RLS
- [ ] GitHub Actions CI

### Aşama 4: Portfolyo cilası

- [ ] Sentetik CV veri seti (gerçek CV kullanılmayacak)
- [ ] Değerlendirme: insan sıralaması ile sistem sıralamasının karşılaştırılması (ör. Spearman korelasyonu)
- [ ] Güçlü README: mimari diyagram, ekran görüntüleri, kısa demo videosu
- [ ] KVKK/GDPR ve etik bölümü
- [ ] Canlı demo yayını (Vercel + Railway/Render)

---

## 11. Maliyet Notu

800 CV için küçük model ve batch API ile birkaç dolar civarı. Embedding yerelde çalıştığı için ek maliyet yok.

---

## 12. Teknik Notlar ve Bilinen Konular

- **Supabase anahtarları:** Yeni CLI sürümü `service_role`/`anon` yerine **Secret** (`sb_secret_...`) ve **Publishable** (`sb_publishable_...`) anahtarlarını veriyor. Backend `SUPABASE_SERVICE_KEY` için Secret'ı, frontend Publishable'ı kullanacak.
- **Sanal ortam konumu:** Docker imajında `.venv` `/opt/venv` içinde tutuluyor. `./backend` klasörü `/app` üzerine bağlandığı için `/app/.venv` kullanılsaydı eziliyordu.
- **Docker'dan Supabase'e erişim:** Konteynerler yerel Supabase'e `host.docker.internal` üzerinden bağlanıyor (Linux için `extra_hosts: host-gateway` gerekli).
- **Celery uyarısı:** Worker root olarak çalıştığı için güvenlik uyarısı veriyor. Geliştirmede zararsız, canlıya çıkarken root olmayan kullanıcıya geçilecek.
- **Celery concurrency:** Varsayılan 20 süreç geliştirme için fazla. `--concurrency=2` ile sınırlanacak.
- **Ağ güvenliği:** Yerel Supabase servisleri `0.0.0.0`'a bağlanıyor. Ortak ağlarda `supabase stop` ile kapatılmalı.

---

## 13. Açık Sorular

1. ~~İşletim sistemi~~ → Linux (netleşti)
2. ~~Supabase hesabı mı, yerel mi?~~ → Önce yerel Supabase CLI (netleşti)
3. Python ve TypeScript deneyim seviyesi nedir? (kod açıklamalarının detayı buna göre ayarlanacak)

---

## 14. Sıradaki Adım

1. `curl localhost:8000/health` çıktısını doğrulamak, ilk commit'i atmak, GitHub deposunu oluşturmak.
2. `docker compose exec backend alembic upgrade head` ile migration'ı uygulamak ve tabloları doğrulamak.
3. **Aşama 1, adım 3:** CV yükleme (Supabase Storage) ve PDF/DOCX metin çıkarma servisi.

---

## Karar Günlüğü

| Karar | Seçim | Gerekçe |
| --- | --- | --- |
| Backend | Python + FastAPI | AI ve belge işleme kütüphaneleri için en uygun ekosistem |
| Frontend | Next.js | Kullanıcı tercihi |
| Veritabanı | Supabase | Postgres, pgvector, Auth ve Storage tek serviste |
| Supabase kurulumu | Yerel CLI ile başla | Hesap ve internet bağımlılığı olmadan geliştirme, sonra buluta taşınabilir |
| OCR | Claude PDF/görsel girişi | Ek kurulum yok, Türkçe karakterlerde daha başarılı |
| Embedding | multilingual-e5 (yerel) | Türkçe destek, ücretsiz, veri dışarı çıkmaz |
| Kuyruk | Celery + Redis | Toplu işleme için |
| İşletim sistemi | Linux (Pop!_OS) | Geliştirme doğrudan yerelde, WSL2 gerekmez |
| IDE | VS Code | İki dili de iyi destekler, ücretsiz, yaygın |
| Backend çalıştırma | Docker Compose içinde | Backend, worker ve Redis tek komutla kalkar, ortam farkı olmaz |