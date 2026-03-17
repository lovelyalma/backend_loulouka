from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import verify_token
from app.schemas.user import UserCreate, UserLogin, UserPrivate, Token
from app.services.auth_service import register_user, login_user, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

# ----------------------------------------
# INSCRIPTION
# ----------------------------------------

@router.post("/register", response_model=UserPrivate, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Inscrit un nouvel utilisateur"""
    try:
        user = await register_user(db, user_data)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

# ----------------------------------------
# LOGIN
# ----------------------------------------

@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Connecte un utilisateur"""
    try:
        result = await login_user(db, user_data.email, user_data.password)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )

# ----------------------------------------
# PROFIL DE L'UTILISATEUR CONNECTÉ
# ----------------------------------------

@router.get("/me", response_model=UserPrivate)
async def get_me(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne le profil de l'utilisateur connecté"""

    # 1. Vérifier le token
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré"
        )

    # 2. Récupérer l'utilisateur
    user_id = int(payload.get("sub"))
    user = await get_current_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilisateur introuvable"
        )

    return user

# ----------------------------------------
# REFRESH TOKEN
# ----------------------------------------

@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):
    """Génère un nouvel access token depuis le refresh token"""
    from app.core.security import create_access_token, create_refresh_token

    # 1. Vérifier le refresh token
    payload = verify_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token invalide ou expiré"
        )

    # 2. Vérifier que l'utilisateur existe toujours
    user_id = int(payload.get("sub"))
    user = await get_current_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilisateur introuvable"
        )

    # 3. Générer de nouveaux tokens
    return {
        "access_token": create_access_token({"sub": str(user_id)}),
        "refresh_token": create_refresh_token({"sub": str(user_id)}),
        "token_type": "bearer"
    }