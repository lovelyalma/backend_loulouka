from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.routes.users import get_current_user
from app.services.like_service import (
    like_user,
    unlike_user,
    get_my_matches,
    get_my_likers
)

router = APIRouter(prefix="/likes", tags=["Likes & Matchs"])

# ----------------------------------------
# LIKER UN UTILISATEUR
# ----------------------------------------

@router.post("/{liked_id}", status_code=status.HTTP_200_OK)
async def like(
    liked_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Like un utilisateur"""
    user = await get_current_user(token, db)
    return await like_user(db, user.id, liked_id)

# ----------------------------------------
# UNLIKER UN UTILISATEUR
# ----------------------------------------

@router.delete("/{liked_id}", status_code=status.HTTP_200_OK)
async def unlike(
    liked_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retire un like"""
    user = await get_current_user(token, db)
    return await unlike_user(db, user.id, liked_id)

# ----------------------------------------
# VOIR SES MATCHS
# ----------------------------------------

@router.get("/matches", status_code=status.HTTP_200_OK)
async def get_matches(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne tous les matchs de l'utilisateur connecté"""
    user = await get_current_user(token, db)
    return await get_my_matches(db, user.id)

# ----------------------------------------
# VOIR QUI M'A LIKÉ
# ----------------------------------------

@router.get("/likers", status_code=status.HTTP_200_OK)
async def get_likers(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne les utilisateurs qui ont liké sans match"""
    user = await get_current_user(token, db)
    return await get_my_likers(db, user.id)