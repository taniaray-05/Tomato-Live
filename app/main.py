import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI
from sqlalchemy import text
from app.config import settings
from app.db import engine
from app.errors import register_error_handlers
from app.models import Base
from app.redis_client import r
from app.routers import orders, eval, riders, payments, tracking, support
from app.services.dispatch import worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    task = asyncio.create_task(worker())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError): await task
    await r.aclose()
    await engine.dispose()

app = FastAPI(title="Tomato Live API", version="1.0.0", docs_url="/docs", lifespan=lifespan)
register_error_handlers(app)
app.include_router(orders.router)
app.include_router(riders.router)
app.include_router(payments.router)
app.include_router(tracking.router)
app.include_router(support.router)
if settings.eval_enabled:
    app.include_router(eval.router)

@app.get("/health", tags=["system"])
async def health():
    async with engine.connect() as conn: await conn.execute(text("SELECT 1"))
    await r.ping()
    return {"status": "ok", "database": "ok", "redis": "ok"}
