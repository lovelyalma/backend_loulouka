from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
from app.models.user import Gender

# ----------------------------------------
# BASE - champs communs
# ----------------------------------------

class UserBase(BaseModel):
    email: EmailStr
    username: str
    first_name: str
    last_name: str

# ----------------------------------------
# INSCRIPTION
# ----------------------------------------

class UserCreate(UserBase):
    password: str
    phone: Optional[str] = None

    @field_validator("password")
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Le mot de passe doit avoir au moins 8 caractères")
        if not any(c.isupper() for c in v):
            raise ValueError("Le mot de passe doit contenir au moins une majuscule")
        if not any(c.isdigit() for c in v):
            raise ValueError("Le mot de passe doit contenir au moins un chiffre")
        return v

    @field_validator("username")
    def username_valid(cls, v):
        if len(v) < 3:
            raise ValueError("Le username doit avoir au moins 3 caractères")
        if not v.isalnum():
            raise ValueError("Le username ne doit contenir que des lettres et chiffres")
        return v.lower()

# ----------------------------------------
# MISE À JOUR DU PROFIL
# ----------------------------------------

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    bio: Optional[str] = None
    birthdate: Optional[datetime] = None
    gender: Optional[Gender] = None
    city: Optional[str] = None
    country: Optional[str] = None

# ----------------------------------------
# RÉPONSE PUBLIQUE (ce qu'on envoie à Expo)
# ----------------------------------------

class UserPublic(BaseModel):
    id: int
    username: str
    first_name: str
    last_name: str
    bio: Optional[str] = None
    avatar: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}

# ----------------------------------------
# RÉPONSE PRIVÉE (profil de l'utilisateur connecté)
# ----------------------------------------

class UserPrivate(UserPublic):
    email: str
    phone: Optional[str] = None
    gender: Optional[Gender] = None
    birthdate: Optional[datetime] = None
    is_active: bool
    last_seen: Optional[datetime] = None

    model_config = {"from_attributes": True}

# ----------------------------------------
# LOGIN
# ----------------------------------------

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# ----------------------------------------
# TOKEN JWT
# ----------------------------------------

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    user_id: Optional[int] = None