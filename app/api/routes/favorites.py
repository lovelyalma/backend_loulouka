from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.routes.users import get_current_user
from app.services.favorite_service import (
    add_favorite,
    remove_favorite,
    get_my_favorites
)
from app.services.block_service import (
    block_user,
    unblock_user,
    get_blocked_users
)
from typing import Optional

router = APIRouter(tags=["Favoris & Blocage"])

# ----------------------------------------
# FAVORIS
# ----------------------------------------

@router.post("/favorites/{favorite_id}", status_code=status.HTTP_200_OK)
async def add_to_favorites(
    favorite_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await add_favorite(db, user.id, favorite_id)

@router.delete("/favorites/{favorite_id}", status_code=status.HTTP_200_OK)
async def remove_from_favorites(
    favorite_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await remove_favorite(db, user.id, favorite_id)

@router.get("/favorites", status_code=status.HTTP_200_OK)
async def get_favorites(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await get_my_favorites(db, user.id)

# ----------------------------------------
# BLOCAGE
# ----------------------------------------

@router.post("/blocks/{blocked_id}", status_code=status.HTTP_200_OK)
async def block(
    blocked_id: int,
    token: str,
    reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await block_user(db, user.id, blocked_id, reason)

@router.delete("/blocks/{blocked_id}", status_code=status.HTTP_200_OK)
async def unblock(
    blocked_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await unblock_user(db, user.id, blocked_id)

@router.get("/blocks", status_code=status.HTTP_200_OK)
async def get_blocks(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    user = await get_current_user(token, db)
    return await get_blocked_users(db, user.id)