from fastapi import APIRouter
from redis import Redis
from sqlalchemy import text

from app.core.config import settings
from app.core.db import engine

router = APIRouter()


@router.get("/health")
def health():
    status = {"api": "ok", "db": "error", "redis": "error"}
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        status["db"] = "ok"
    except Exception as e:  # noqa: BLE001
        status["db"] = f"error: {type(e).__name__}"
    try:
        Redis.from_url(settings.redis_url).ping()
        status["redis"] = "ok"
    except Exception as e:  # noqa: BLE001
        status["redis"] = f"error: {type(e).__name__}"
    return status
