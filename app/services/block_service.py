from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException
from app.models.block import Block
from app.models.user import User

# ----------------------------------------
# BLOQUER UN UTILISATEUR
# ----------------------------------------

async def block_user(
    db: AsyncSession,
    blocker_id: int,
    blocked_id: int,
    reason: str = None
) -> dict:
    """Bloque un utilisateur"""

    if blocker_id == blocked_id:
        raise HTTPException(status_code=400, detail="Tu ne peux pas te bloquer toi-même")

    existing = await db.execute(
        select(Block).where(
            and_(Block.blocker_id == blocker_id, Block.blocked_id == blocked_id)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Utilisateur déjà bloqué")

    new_block = Block(
        blocker_id=blocker_id,
        blocked_id=blocked_id,
        reason=reason
    )
    db.add(new_block)
    await db.flush()

    return {"message": "Utilisateur bloqué"}

# ----------------------------------------
# DÉBLOQUER UN UTILISATEUR
# ----------------------------------------

async def unblock_user(db: AsyncSession, blocker_id: int, blocked_id: int) -> dict:
    """Débloque un utilisateur"""

    result = await db.execute(
        select(Block).where(
            and_(Block.blocker_id == blocker_id, Block.blocked_id == blocked_id)
        )
    )
    block = result.scalar_one_or_none()

    if not block:
        raise HTTPException(status_code=404, detail="Blocage introuvable")

    await db.delete(block)
    await db.flush()

    return {"message": "Utilisateur débloqué"}

# ----------------------------------------
# VOIR SES UTILISATEURS BLOQUÉS
# ----------------------------------------

async def get_blocked_users(db: AsyncSession, user_id: int) -> list:
    """Retourne la liste des utilisateurs bloqués"""

    result = await db.execute(
        select(Block).where(Block.blocker_id == user_id)
    )
    blocks = result.scalars().all()

    blocked_list = []
    for block in blocks:
        user_result = await db.execute(
            select(User).where(User.id == block.blocked_id)
        )
        user = user_result.scalar_one_or_none()
        if user:
            blocked_list.append({
                "user_id": user.id,
                "username": user.username,
                "first_name": user.first_name,
                "avatar": user.avatar,
                "reason": block.reason,
                "blocked_at": block.created_at
            })

    return blocked_list

# ----------------------------------------
# VÉRIFIER SI BLOQUÉ
# ----------------------------------------

async def is_blocked(
    db: AsyncSession,
    user_id: int,
    other_id: int
) -> bool:
    """Vérifie si deux utilisateurs se sont bloqués"""

    result = await db.execute(
        select(Block).where(
            and_(Block.blocker_id == user_id, Block.blocked_id == other_id)
        )
    )
    return result.scalar_one_or_none() is not None