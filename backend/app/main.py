from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from backend.app.db import engine, init_db
from backend.app.routers import analyze, auth, extras, pantry


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="FoodFresh AI API", version="2.0.0", lifespan=lifespan,
              description="Deep-learning food recognition (PyTorch) and freshness detection (TensorFlow).")
for module in (auth, analyze, pantry, extras):
    app.include_router(module.router)


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": engine.dialect.name}
