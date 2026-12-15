from functools import lru_cache

from app.config import get_settings
from app.llm.factory import build_router
from app.llm.router import Router


@lru_cache
def get_router() -> Router:
    # Shared router for debates that use the server's own keys. Debates with user keys never touch it.
    return build_router(get_settings())
