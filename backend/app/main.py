from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import candidates, health, jobs, scoring
from app.core.config import settings

app = FastAPI(title="CV Ranker", version="0.1.0")

# The frontend origin is configurable so deployments can restrict access to their own host.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(jobs.router)
app.include_router(candidates.router)
app.include_router(scoring.router)
