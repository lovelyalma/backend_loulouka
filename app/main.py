from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.database import engine, Base
from app.api.routes import auth

# ----------------------------------------
# CRÉATION DES TABLES AU DÉMARRAGE
# ----------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Au démarrage : crée les tables si elles n'existent pas
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables créées avec succès")
    yield
    # À l'arrêt : ferme les connexions
    await engine.dispose()
    print("👋 Serveur arrêté proprement")

# ----------------------------------------
# INITIALISATION DE FASTAPI
# ----------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API de l'application de rencontre Loulouka",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# ----------------------------------------
# CORS - autoriser Expo à parler à l'API
# ----------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production on mettra l'URL exacte
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------
# ROUTES
# ----------------------------------------

app.include_router(auth.router)

# ----------------------------------------
# ROUTE DE TEST
# ----------------------------------------

@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": " Loulouka API is running !",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}