import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import debates
from app.config import get_settings
from app.db import repo
from app.db.session import SessionLocal, init_db


class RedactingFilter(logging.Filter):
    # Last line of defence: no log line may carry a key, even if a library prints a request.
    def filter(self, record: logging.LogRecord) -> bool:
        from app.llm.secrets import redact

        record.msg = redact(str(record.msg))
        return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.getLogger().addFilter(RedactingFilter())
    init_db()
    with SessionLocal() as db:
        repo.fail_orphans(db)
    yield


app = FastAPI(title="TheConclusion", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(debates.router)
