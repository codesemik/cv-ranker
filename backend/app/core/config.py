from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    redis_url: str = "redis://localhost:6379/0"
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_service_key: str = ""
    anthropic_api_key: str = ""


settings = Settings()
