"""Supabase Storage: CV dosyalarını özel (private) bir bucket'ta saklar."""
from functools import lru_cache

from supabase import Client, create_client

from app.core.config import settings

NOT_CONFIGURED = (
    "SUPABASE_SERVICE_KEY boş. `supabase status` çıktısındaki Secret anahtarını .env dosyasına "
    "yaz, sonra `docker compose up -d` ile backend'i yeniden oluştur (restart .env'i yeniden okumaz)."
)


JWS_HINT = (
    "Yerel Supabase Storage `sb_secret_...` anahtarını kabul etmiyor. .env içindeki "
    "SUPABASE_SERVICE_KEY için JWT biçimli (eyJ... ile başlayan) service_role anahtarını kullan: "
    "supabase/.temp/start-secrets/*/env/docker.env dosyasındaki SUPABASE_SERVICE_ROLE_KEY. "
    "Sonra `docker compose up -d`. (Bulut projesinde sb_secret anahtarı sorunsuz çalışır.)"
)


class StorageNotConfigured(RuntimeError):
    pass


def check_configured() -> None:
    """Yapılandırma eksikse hemen anlaşılır bir hata ver (dosya dosya 'failed' yazmak yerine)."""
    if not settings.supabase_service_key:
        raise StorageNotConfigured(NOT_CONFIGURED)


@lru_cache
def _client() -> Client:
    check_configured()
    return create_client(settings.supabase_url, settings.supabase_service_key)


_bucket_ready = False


def _ensure_bucket() -> None:
    """Bucket yoksa oluşturur. Yalnızca BAŞARIDA önbelleğe alır: bir kez hata alınca
    (ör. Supabase henüz kalkmamıştı) sonsuza dek 'yok' sayılmasın diye lru_cache kullanmıyoruz."""
    global _bucket_ready
    if _bucket_ready:
        return
    storage = _client().storage
    try:
        storage.get_bucket(settings.storage_bucket)
    except Exception:  # noqa: BLE001  (bucket yok; oluşturmayı dene, gerçek hata varsa burada fırlar)
        storage.create_bucket(settings.storage_bucket, options={"public": False})
    _bucket_ready = True


def upload_cv(path: str, data: bytes, content_type: str) -> None:
    try:
        _ensure_bucket()
        _client().storage.from_(settings.storage_bucket).upload(
            path, data, {"content-type": content_type}
        )
    except Exception as e:
        if "Invalid Compact JWS" in str(e):
            raise RuntimeError(JWS_HINT) from e
        raise


def download_cv(path: str) -> bytes:
    """Worker için Storage'dan CV dosyasını indirir."""
    _ensure_bucket()
    return _client().storage.from_(settings.storage_bucket).download(path)


def delete_cv(path: str) -> None:
    """Remove one previously stored CV. The caller must verify row ownership first."""
    _ensure_bucket()
    _client().storage.from_(settings.storage_bucket).remove([path])
