from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token

# ----------------------------------------
# UTILITAIRES
# ----------------------------------------

async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """Cherche un utilisateur par email"""
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()

async def get_user_by_username(db: AsyncSession, username: str) -> Optional[User]:
    """Cherche un utilisateur par username"""
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()

async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    """Cherche un utilisateur par ID"""
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()

# ----------------------------------------
# INSCRIPTION
# ----------------------------------------

async def register_user(db: AsyncSession, user_data: UserCreate) -> User:
    """Inscrit un nouvel utilisateur"""

    # 1. Vérifier si email déjà utilisé
    existing_email = await get_user_by_email(db, user_data.email)
    if existing_email:
        raise ValueError("Cet email est déjà utilisé")

    # 2. Vérifier si username déjà utilisé
    existing_username = await get_user_by_username(db, user_data.username)
    if existing_username:
        raise ValueError("Ce username est déjà pris")

    # 3. Créer l'utilisateur
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        phone=user_data.phone,
        hashed_password=hash_password(user_data.password),
    )

    # 4. Sauvegarder dans MySQL
    db.add(new_user)
    await db.flush()  # génère l'ID sans encore committer
    await db.refresh(new_user)  # recharge l'objet avec l'ID généré

    return new_user

# ----------------------------------------
# LOGIN
# ----------------------------------------

async def login_user(db: AsyncSession, email: str, password: str) -> dict:
    """Connecte un utilisateur et retourne les tokens"""

    # 1. Vérifier si l'utilisateur existe
    user = await get_user_by_email(db, email)
    if not user:
        raise ValueError("Email ou mot de passe incorrect")

    # 2. Vérifier le mot de passe
    if not verify_password(password, user.hashed_password):
        raise ValueError("Email ou mot de passe incorrect")

    # 3. Vérifier si le compte est actif
    if not user.is_active:
        raise ValueError("Ce compte a été désactivé")

    # 4. Vérifier si le compte est banni
    if user.is_banned:
        raise ValueError("Ce compte a été banni")

    # 5. Générer les tokens
    access_token = create_access_token({"sub": str(user.id)})
    refresh_token = create_refresh_token({"sub": str(user.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": user
    }

# ----------------------------------------
# VÉRIFIER L'UTILISATEUR CONNECTÉ
# ----------------------------------------

async def get_current_user(db: AsyncSession, user_id: int) -> Optional[User]:
    """Retourne l'utilisateur connecté depuis son ID dans le token"""
    user = await get_user_by_id(db, user_id)
    if not user or not user.is_active:
        return None
    return user