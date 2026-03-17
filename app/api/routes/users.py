from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import verify_token
from app.schemas.user import UserPublic, UserPrivate, UserUpdate
from app.services.user_service import (
    get_user_profile,
    update_user_profile,
    update_avatar,
    update_cover_photo,
    deactivate_account
)
from app.services.auth_service import get_user_by_id

router = APIRouter(prefix="/users", tags=["Users"])

# ----------------------------------------
# DÉPENDANCE - Récupère l'utilisateur connecté
# ----------------------------------------

async def get_current_user(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Dépendance réutilisable dans tous les endpoints protégés"""
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré"
        )
    user_id = int(payload.get("sub"))
    user = await get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilisateur introuvable"
        )
    return user

# ----------------------------------------
# VOIR SON PROPRE PROFIL
# ----------------------------------------

@router.get("/me", response_model=UserPrivate)
async def get_my_profile(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne le profil complet de l'utilisateur connecté"""
    return await get_current_user(token, db)

# ----------------------------------------
# MODIFIER SON PROFIL
# ----------------------------------------

@router.put("/me", response_model=UserPrivate)
async def update_my_profile(
    update_data: UserUpdate,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Modifie les infos du profil"""
    user = await get_current_user(token, db)
    return await update_user_profile(db, user, update_data)

# ----------------------------------------
# UPLOAD AVATAR
# ----------------------------------------

@router.post("/me/avatar", response_model=UserPrivate)
async def upload_avatar(
    token: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload ou remplace la photo de profil"""
    user = await get_current_user(token, db)
    return await update_avatar(db, user, file)

# ----------------------------------------
# UPLOAD PHOTO DE COUVERTURE
# ----------------------------------------

@router.post("/me/cover", response_model=UserPrivate)
async def upload_cover(
    token: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload ou remplace la photo de couverture"""
    user = await get_current_user(token, db)
    return await update_cover_photo(db, user, file)

# ----------------------------------------
# VOIR LE PROFIL D'UN AUTRE UTILISATEUR
# ----------------------------------------

@router.get("/{username}", response_model=UserPublic)
async def get_profile(
    username: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne le profil public d'un utilisateur"""
    return await get_user_profile(db, username)

# ----------------------------------------
# DÉSACTIVER SON COMPTE
# ----------------------------------------

@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_my_account(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Désactive le compte de l'utilisateur connecté"""
    user = await get_current_user(token, db)
    return await deactivate_account(db, user)