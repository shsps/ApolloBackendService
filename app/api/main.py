from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.storage.db import init_db
from app.storage.seed import ensure_default_admin
from app.api.routes.auth import router as auth_router
from app.api.routes.me import router as me_router
from app.api.routes.admin import router as admin_router
from app.api.routes.service import router as service_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_default_admin()
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(auth_router)
app.include_router(me_router)
app.include_router(admin_router)
app.include_router(service_router)


@app.get("/health")
def health():
    return {"ok": True}