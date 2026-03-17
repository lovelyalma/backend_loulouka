from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Loulouka"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Base de données
    DATABASE_URL: str

    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Fichiers
    MAX_FILE_SIZE: int = 10485760
    UPLOAD_DIR: str = "uploads/"

    class Config:
        env_file = ".env"

# Instance unique utilisée partout dans le projet
settings = Settings()