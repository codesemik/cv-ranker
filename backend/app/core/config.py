import uuid

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    redis_url: str = "redis://localhost:6379/0"
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_service_key: str = ""
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    private_demo_mode: bool = False
    demo_allowed_user_ids: list[uuid.UUID] = []
    gemini_api_key: str = ""

    # Puanlama (rubrik).
    # gemini-3.8-flash: en yetenekli, ancak ücretsiz katmanda yoğun dönemlerde
    # 503/timeout alabilir. Kararlı alternatif: gemini-3.5-flash-lite (~1-2 s/CV).
    scoring_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "intfloat/multilingual-e5-base"
    # interactions.create() için tek-istek timeout'u (saniye, Python float).
    # SDK bu değeri her retry hop'una ayrı ayrı uygular.
    scoring_request_timeout_s: float = 60.0
    max_cv_chars: int = 30_000  # çok uzun CV'ler LLM'e giderken bu kadarına kırpılır

    # CV yükleme
    storage_bucket: str = "cvs"
    max_upload_mb: int = 10

settings = Settings()
