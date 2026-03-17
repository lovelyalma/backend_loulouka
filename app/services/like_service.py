from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException
from app.models.like import Like
from app.models.user import User

# ----------------------------------------
# LIKER UN UTILISATEUR
# ----------------------------------------

async def like_user(db: AsyncSession, liker_id: int, liked_id: int) -> dict:
    """Like un utilisateur et vérifie si c'est un match"""

    # 1. Pas se liker soi-même
    if liker_id == liked_id:
        raise HTTPException(status_code=400, detail="Tu ne peux pas te liker toi-même")

    # 2. Vérifier si le like existe déjà
    existing = await db.execute(
        select(Like).where(
            and_(Like.liker_id == liker_id, Like.liked_id == liked_id)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Tu as déjà liké cet utilisateur")

    # 3. Vérifier si l'autre a déjà liké (match potentiel)
    reverse_like = await db.execute(
        select(Like).where(
            and_(Like.liker_id == liked_id, Like.liked_id == liker_id)
        )
    )
    reverse = reverse_like.scalar_one_or_none()
    is_match = reverse is not None

    # 4. Créer le like
    new_like = Like(
        liker_id=liker_id,
        liked_id=liked_id,
        is_match=is_match
    )
    db.add(new_like)

    # 5. Si match, mettre à jour le like inverse aussi
    if is_match:
        reverse.is_match = True

    await db.flush()

    return {
        "message": "Match ! Vous vous êtes likés mutuellement ! 💕" if is_match else "Like envoyé !",
        "is_match": is_match
    }

# ----------------------------------------
# UNLIKER UN UTILISATEUR
# ----------------------------------------

async def unlike_user(db: AsyncSession, liker_id: int, liked_id: int) -> dict:
    """Retire un like"""

    result = await db.execute(
        select(Like).where(
            and_(Like.liker_id == liker_id, Like.liked_id == liked_id)
        )
    )
    like = result.scalar_one_or_none()

    if not like:
        raise HTTPException(status_code=404, detail="Like introuvable")

    # Si c'était un match, on retire le match de l'autre aussi
    if like.is_match:
        reverse = await db.execute(
            select(Like).where(
                and_(Like.liker_id == liked_id, Like.liked_id == liker_id)
            )
        )
        reverse_like = reverse.scalar_one_or_none()
        if reverse_like:
            reverse_like.is_match = False

    await db.delete(like)
    await db.flush()

    return {"message": "Like retiré"}

# ----------------------------------------
# VOIR SES MATCHS
# ----------------------------------------

async def get_my_matches(db: AsyncSession, user_id: int) -> list:
    """Retourne tous les matchs de l'utilisateur"""

    result = await db.execute(
        select(Like).where(
            and_(Like.liker_id == user_id, Like.is_match == True)
        )
    )
    likes = result.scalars().all()

    # Récupérer les profils des matchs
    matches = []
    for like in likes:
        user_result = await db.execute(
            select(User).where(User.id == like.liked_id)
        )
        matched_user = user_result.scalar_one_or_none()
        if matched_user and matched_user.is_active:
            matches.append({
                "user_id": matched_user.id,
                "username": matched_user.username,
                "first_name": matched_user.first_name,
                "last_name": matched_user.last_name,
                "avatar": matched_user.avatar,
                "city": matched_user.city,
                "matched_at": like.created_at
            })

    return matches

# ----------------------------------------
# VOIR QUI M'A LIKÉ
# ----------------------------------------

async def get_my_likers(db: AsyncSession, user_id: int) -> list:
    """Retourne les utilisateurs qui ont liké sans match"""

    result = await db.execute(
        select(Like).where(
            and_(Like.liked_id == user_id, Like.is_match == False)
        )
    )
    likes = result.scalars().all()

    likers = []
    for like in likes:
        user_result = await db.execute(
            select(User).where(User.id == like.liker_id)
        )
        liker = user_result.scalar_one_or_none()
        if liker and liker.is_active:
            likers.append({
                "user_id": liker.id,
                "username": liker.username,
                "first_name": liker.first_name,
                "avatar": liker.avatar,
                "liked_at": like.created_at
            })

    return likers