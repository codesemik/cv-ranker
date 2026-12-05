import uuid
from functools import lru_cache

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import create_client

from app.core.config import settings

bearer = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def _supabase_auth_client():
    if not settings.supabase_url or not settings.supabase_service_key:
        raise HTTPException(503, "Supabase Auth yapılandırması eksik.")
    return create_client(settings.supabase_url, settings.supabase_service_key)


def get_current_owner(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> uuid.UUID:
    """Verify the access token with Supabase Auth and return its user UUID."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Giriş gerekli.", headers={"WWW-Authenticate": "Bearer"})
    try:
        user = _supabase_auth_client().auth.get_user(credentials.credentials).user
        if user is None:
            raise ValueError("Token kullanıcısı bulunamadı")
        owner_id = uuid.UUID(user.id)
        if settings.private_demo_mode:
            if not settings.demo_allowed_user_ids:
                raise HTTPException(503, "Özel demo kullanıcı izin listesi yapılandırılmamış.")
            if owner_id not in settings.demo_allowed_user_ids:
                raise HTTPException(403, "Bu demo hesabına erişim iznin yok.")
        return owner_id
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(401, "Oturum geçersiz veya süresi dolmuş.",
                            headers={"WWW-Authenticate": "Bearer"}) from exc
