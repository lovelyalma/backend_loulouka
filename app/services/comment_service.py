from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException
from app.models.comment import Comment
from app.models.user import User
from app.services.block_service import is_blocked

async def add_comment(
    db: AsyncSession,
    author_id: int,
    target_user_id: int,
    content: str
) -> dict:
    """Ajoute un commentaire sur le profil d'un utilisateur"""

    if author_id == target_user_id:
        raise HTTPException(status_code=400, detail="Tu ne peux pas commenter ton propre profil")

    if await is_blocked(db, author_id, target_user_id):
        raise HTTPException(status_code=403, detail="Tu as bloqué cet utilisateur")

    if await is_blocked(db, target_user_id, author_id):
        raise HTTPException(status_code=403, detail="Cet utilisateur t'a bloqué")

    if not content or len(content.strip()) == 0:
        raise HTTPException(status_code=400, detail="Le commentaire ne peut pas être vide")

    if len(content) > 500:
        raise HTTPException(status_code=400, detail="Commentaire trop long (max 500 caractères)")

    new_comment = Comment(
        author_id=author_id,
        target_user_id=target_user_id,
        content=content.strip()
    )
    db.add(new_comment)
    await db.flush()
    await db.refresh(new_comment)

    return {
        "id": new_comment.id,
        "content": new_comment.content,
        "author_id": author_id,
        "target_user_id": target_user_id,
        "created_at": str(new_comment.created_at)
    }

async def get_user_comments(
    db: AsyncSession,
    target_user_id: int,
    limit: int = 20,
    offset: int = 0
) -> list:
    """Retourne les commentaires d'un profil"""

    result = await db.execute(
        select(Comment).where(
            and_(
                Comment.target_user_id == target_user_id,
                Comment.is_deleted == False
            )
        ).order_by(Comment.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    comments = result.scalars().all()

    comment_list = []
    for comment in comments:
        author_result = await db.execute(
            select(User).where(User.id == comment.author_id)
        )
        author = author_result.scalar_one_or_none()
        if author:
            comment_list.append({
                "id": comment.id,
                "content": comment.content,
                "author_id": author.id,
                "author_username": author.username,
                "author_avatar": author.avatar,
                "created_at": comment.created_at
            })

    return comment_list

async def delete_comment(
    db: AsyncSession,
    user_id: int,
    comment_id: int
) -> dict:
    """Supprime un commentaire — auteur ou propriétaire du profil"""

    result = await db.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(status_code=404, detail="Commentaire introuvable")

    # L'auteur OU le propriétaire du profil peut supprimer
    if comment.author_id != user_id and comment.target_user_id != user_id:
        raise HTTPException(status_code=403, detail="Tu ne peux pas supprimer ce commentaire")

    comment.is_deleted = True
    await db.flush()

    return {"message": "Commentaire supprimé"}