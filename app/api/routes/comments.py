from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.routes.users import get_current_user
from app.services.comment_service import (
    add_comment,
    get_user_comments,
    delete_comment
)
from pydantic import BaseModel

router = APIRouter(prefix="/comments", tags=["Commentaires"])

class CommentCreate(BaseModel):
    content: str

@router.post("/{target_user_id}", status_code=status.HTTP_201_CREATED)
async def post_comment(
    target_user_id: int,
    comment_data: CommentCreate,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Poste un commentaire sur le profil d'un utilisateur"""
    user = await get_current_user(token, db)
    return await add_comment(db, user.id, target_user_id, comment_data.content)

@router.get("/{target_user_id}", status_code=status.HTTP_200_OK)
async def get_comments(
    target_user_id: int,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Retourne les commentaires d'un profil — public"""
    return await get_user_comments(db, target_user_id, limit, offset)

@router.delete("/{comment_id}", status_code=status.HTTP_200_OK)
async def remove_comment(
    comment_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Supprime un commentaire"""
    user = await get_current_user(token, db)
    return await delete_comment(db, user.id, comment_id)