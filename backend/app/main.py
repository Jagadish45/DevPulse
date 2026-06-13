# backend/app/main.py
import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.auth import router as auth_router
from app.routes.github import router as github_router
from app.routes.dashboard import router as dashboard_router
from app.database import engine
from app import models

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


def init_db_with_retries(max_attempts: int = 6, base_delay: float = 2.0) -> None:
    """
    Create tables on startup if they don't exist. Postgres on Railway can be
    momentarily unreachable when a deploy lines up with the DB restarting, so
    we retry instead of crashing the container.
    """
    last_err: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            models.Base.metadata.create_all(bind=engine)
            logger.info("DB schema ensured (attempt %d/%d)", attempt, max_attempts)
            return
        except OperationalError as exc:
            last_err = exc
            delay = base_delay * attempt
            logger.warning(
                "DB not reachable (attempt %d/%d): %s. Retrying in %.1fs",
                attempt, max_attempts, exc.__class__.__name__, delay,
            )
            time.sleep(delay)
    logger.error(
        "Could not initialize DB schema after %d attempts: %s",
        max_attempts, last_err,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_with_retries()
    yield


app = FastAPI(title="DevPulse API", version="1.0.0", lifespan=lifespan)

DEFAULT_ORIGINS = ",".join([
    "http://localhost:3000",
    "http://localhost:5173",
    "https://devpulsefrontend-production.up.railway.app",
])
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, tags=["auth"])
app.include_router(github_router, prefix="/api", tags=["github"])
app.include_router(dashboard_router, prefix="/api", tags=["dashboard"])


@app.get("/health")
def health():
    return {"status": "ok"}
