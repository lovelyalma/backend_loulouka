from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import UploadFile, HTTPException
from typing import Optional
from app.models.user import User
from app.schemas.user import UserUpdate
from app.utils.file_upload import save_image, delete_file

# ----------------------------------------
# RÉCUPÉRER UN PROFIL PUBLIC
# ----------------------------------------

async def get_user_profile(db: AsyncSession, username: str) -> Optional[User]:
    """Retourne le profil public d'un utilisateur par son username"""
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if user.is_banned:
        raise HTTPException(status_code=403, detail="Ce compte n'est plus disponible")
    return user

# ----------------------------------------
# METTRE À JOUR LE PROFIL
# ----------------------------------------

async def update_user_profile(
    db: AsyncSession,
    user: User,
    update_data: UserUpdate
) -> User:
    """Met à jour les infos du profil"""

    # On ne met à jour que les champs envoyés (pas None)
    update_dict = update_data.model_dump(exclude_none=True)

    if not update_dict:
        raise HTTPException(status_code=400, detail="Aucune donnée à mettre à jour")

    for field, value in update_dict.items():
        setattr(user, field, value)

    await db.flush()
    await db.refresh(user)
    return user

# ----------------------------------------
# UPLOAD AVATAR
# ----------------------------------------

async def update_avatar(db: AsyncSession, user: User, file: UploadFile) -> User:
    """Met à jour la photo de profil"""

    # Supprimer l'ancien avatar si il existe
    if user.avatar:
        delete_file(user.avatar)

    # Sauvegarder le nouveau
    filepath = await save_image(file, folder="avatars")
    user.avatar = filepath

    await db.flush()
    await db.refresh(user)
    return user

# ----------------------------------------
# UPLOAD PHOTO DE COUVERTURE
# ----------------------------------------

async def update_cover_photo(db: AsyncSession, user: User, file: UploadFile) -> User:
    """Met à jour la photo de couverture"""

    if user.cover_photo:
        delete_file(user.cover_photo)

    filepath = await save_image(file, folder="covers")
    user.cover_photo = filepath

    await db.flush()
    await db.refresh(user)
    return user

# ----------------------------------------
# SUPPRIMER SON COMPTE
# ----------------------------------------

async def deactivate_account(db: AsyncSession, user: User) -> dict:
    """Désactive le compte (soft delete)"""
    user.is_active = False
    await db.flush()
    return {"message": "Compte désactivé avec succès"}