from collections.abc import Iterator
import json

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from fastapi import Depends

from app.core.auth import get_current_owner
from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@event.listens_for(Session, "after_begin")
def _apply_rls_claim(session: Session, transaction, connection) -> None:
    """Set Postgres role/claims for every API transaction so database RLS is active."""
    owner_id = session.info.get("owner_id")
    if owner_id is None:
        return  # Celery tasks use the trusted internal DB session.
    connection.execute(text("SET LOCAL ROLE authenticated"))
    connection.execute(
        text("SELECT set_config('request.jwt.claim.sub', :owner_id, true)"),
        {"owner_id": owner_id},
    )
    connection.execute(
        text("SELECT set_config('request.jwt.claims', :claims, true)"),
        {"claims": json.dumps({"sub": owner_id, "role": "authenticated"})},
    )


def get_db(owner_id=Depends(get_current_owner)) -> Iterator[Session]:
    """Open a per-request DB session with JWT claims attached for PostgreSQL RLS."""
    session = SessionLocal()
    session.info["owner_id"] = str(owner_id)
    try:
        yield session
    finally:
        session.close()
