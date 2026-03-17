from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.database import engine, Base
from app.api.routes import auth, users, likes, favorites, messages, comments, ai

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables créées avec succès")
    yield
    await engine.dispose()
    print("👋 Serveur arrêté proprement")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API de l'application de rencontre Loulouka",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(likes.router)
app.include_router(favorites.router)
app.include_router(messages.router)
app.include_router(comments.router)
app.include_router(ai.router)

@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "🚀 Loulouka API is running !",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}