from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import settings
from app.db import Base, engine
from app.redis_client import get_redis
from app.routers import ai, auth, projects
from app.schemas import HealthOut


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api"):
        client_ip = request.client.host if request.client else "unknown"
        key = f"rl:{client_ip}:{request.url.path}"
        try:
            r = get_redis()
            current = r.incr(key)
            if current == 1:
                r.expire(key, 60)
            if current > settings.rate_limit_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded"},
                    headers={"Retry-After": "60"},
                )
        except Exception:
            pass  # Redis mati tidak boleh mematikan API
    return await call_next(request)


@app.get("/health", response_model=HealthOut)
def health():
    db_status = "ok"
    redis_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover
        db_status = f"error: {exc.__class__.__name__}"
    try:
        get_redis().ping()
    except Exception as exc:  # pragma: no cover
        redis_status = f"error: {exc.__class__.__name__}"
    return HealthOut(status="ok", database=db_status, redis=redis_status)


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(ai.router)
