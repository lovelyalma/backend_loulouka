from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException
from app.models.favorite import Favorite
from app.models.user import User

# ----------------------------------------
# AJOUTER AUX FAVORIS
# ----------------------------------------

async def add_favorite(db: AsyncSession, user_id: int, favorite_id: int) -> dict:
    """Ajoute un utilisateur aux favoris"""

    if user_id == favorite_id:
        raise HTTPException(status_code=400, detail="Tu ne peux pas te mettre en favori")

    # Vérifier si déjà en favori
    existing = await db.execute(
        select(Favorite).where(
            and_(Favorite.user_id == user_id, Favorite.favorite_id == favorite_id)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Déjà dans tes favoris")

    new_favorite = Favorite(user_id=user_id, favorite_id=favorite_id)
    db.add(new_favorite)
    await db.flush()

    return {"message": "Ajouté aux favoris !"}

# ----------------------------------------
# RETIRER DES FAVORIS
# ----------------------------------------

async def remove_favorite(db: AsyncSession, user_id: int, favorite_id: int) -> dict:
    """Retire un utilisateur des favoris"""

    result = await db.execute(
        select(Favorite).where(
            and_(Favorite.user_id == user_id, Favorite.favorite_id == favorite_id)
        )
    )
    favorite = result.scalar_one_or_none()

    if not favorite:
        raise HTTPException(status_code=404, detail="Favori introuvable")

    await db.delete(favorite)
    await db.flush()

    return {"message": "Retiré des favoris"}

# ----------------------------------------
# VOIR SES FAVORIS
# ----------------------------------------

async def get_my_favorites(db: AsyncSession, user_id: int) -> list:
    """Retourne la liste des favoris"""

    result = await db.execute(
        select(Favorite).where(Favorite.user_id == user_id)
    )
    favorites = result.scalars().all()

    favorite_list = []
    for fav in favorites:
        user_result = await db.execute(
            select(User).where(User.id == fav.favorite_id)
        )
        user = user_result.scalar_one_or_none()
        if user and user.is_active:
            favorite_list.append({
                "user_id": user.id,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "avatar": user.avatar,
                "city": user.city,
                "added_at": fav.created_at
            })

    return favorite_list