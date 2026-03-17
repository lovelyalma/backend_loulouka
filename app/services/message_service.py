from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, update
from fastapi import HTTPException
from app.models.message import Message
from app.models.user import User
from app.services.block_service import is_blocked

# ----------------------------------------
# ENVOYER UN MESSAGE
# ----------------------------------------

async def send_message(
    db: AsyncSession,
    sender_id: int,
    receiver_id: int,
    content: str,
    message_type: str = "text",
    media_url: str = None
) -> Message:
    """Envoie un message et le sauvegarde en base"""

    # 1. Pas s'envoyer un message à soi-même
    if sender_id == receiver_id:
        raise HTTPException(status_code=400, detail="Tu ne peux pas te envoyer un message à toi-même")

    # 2. Vérifier que le destinataire existe
    result = await db.execute(select(User).where(User.id == receiver_id))
    receiver = result.scalar_one_or_none()
    if not receiver or not receiver.is_active:
        raise HTTPException(status_code=404, detail="Destinataire introuvable")

    # 3. Vérifier qu'aucun blocage n'existe
    if await is_blocked(db, sender_id, receiver_id):
        raise HTTPException(status_code=403, detail="Tu as bloqué cet utilisateur")
    if await is_blocked(db, receiver_id, sender_id):
        raise HTTPException(status_code=403, detail="Cet utilisateur t'a bloqué")

    # 4. Créer le message
    new_message = Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        content=content,
        message_type=message_type,
        media_url=media_url
    )
    db.add(new_message)
    await db.flush()
    await db.refresh(new_message)

    return new_message

# ----------------------------------------
# RÉCUPÉRER LA CONVERSATION
# ----------------------------------------

async def get_conversation(
    db: AsyncSession,
    user_id: int,
    other_id: int,
    limit: int = 50,
    offset: int = 0
) -> list:
    """Retourne les messages entre deux utilisateurs"""

    result = await db.execute(
        select(Message).where(
            and_(
                Message.is_deleted == False,
                or_(
                    and_(Message.sender_id == user_id, Message.receiver_id == other_id),
                    and_(Message.sender_id == other_id, Message.receiver_id == user_id)
                )
            )
        ).order_by(Message.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    messages = result.scalars().all()
    return list(reversed(messages))

# ----------------------------------------
# MARQUER COMME LU
# ----------------------------------------

async def mark_as_read(
    db: AsyncSession,
    user_id: int,
    other_id: int
) -> dict:
    """Marque tous les messages d'une conversation comme lus"""

    await db.execute(
        update(Message).where(
            and_(
                Message.sender_id == other_id,
                Message.receiver_id == user_id,
                Message.is_read == False
            )
        ).values(is_read=True)
    )
    await db.flush()
    return {"message": "Messages marqués comme lus"}

# ----------------------------------------
# SUPPRIMER UN MESSAGE
# ----------------------------------------

async def delete_message(
    db: AsyncSession,
    user_id: int,
    message_id: int
) -> dict:
    """Supprime un message (soft delete)"""

    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(status_code=404, detail="Message introuvable")

    if message.sender_id != user_id:
        raise HTTPException(status_code=403, detail="Tu ne peux supprimer que tes propres messages")

    message.is_deleted = True
    await db.flush()
    return {"message": "Message supprimé"}

# ----------------------------------------
# LISTE DES CONVERSATIONS
# ----------------------------------------

async def get_conversations(db: AsyncSession, user_id: int) -> list:
    """Retourne la liste des conversations avec le dernier message"""

    result = await db.execute(
        select(Message).where(
            and_(
                Message.is_deleted == False,
                or_(
                    Message.sender_id == user_id,
                    Message.receiver_id == user_id
                )
            )
        ).order_by(Message.created_at.desc())
    )
    all_messages = result.scalars().all()

    # Garder seulement le dernier message par conversation
    conversations = {}
    for msg in all_messages:
        other_id = msg.receiver_id if msg.sender_id == user_id else msg.sender_id
        if other_id not in conversations:
            # Récupérer le profil de l'autre
            user_result = await db.execute(
                select(User).where(User.id == other_id)
            )
            other_user = user_result.scalar_one_or_none()
            if other_user and other_user.is_active:
                conversations[other_id] = {
                    "user_id": other_user.id,
                    "username": other_user.username,
                    "first_name": other_user.first_name,
                    "avatar": other_user.avatar,
                    "last_message": msg.content,
                    "last_message_type": msg.message_type,
                    "last_message_at": msg.created_at,
                    "is_read": msg.is_read if msg.receiver_id == user_id else True
                }

    return list(conversations.values())