from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db, AsyncSessionLocal
from app.core.security import verify_token
from app.api.routes.users import get_current_user
from app.utils.websocket_manager import manager
from app.services.message_service import (
    send_message,
    get_conversation,
    mark_as_read,
    delete_message,
    get_conversations
)
import json

router = APIRouter(prefix="/messages", tags=["Messagerie"])

# ----------------------------------------
# WEBSOCKET - Connexion temps réel
# ----------------------------------------

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """Connexion WebSocket pour le chat temps réel"""

    # 1. Vérifier le token
    payload = verify_token(token)
    if not payload:
        await websocket.close(code=4001)
        return

    user_id = int(payload.get("sub"))

    # 2. Connecter l'utilisateur
    await manager.connect(user_id, websocket)

    try:
        while True:
            # 3. Attendre un message de l'utilisateur
            data = await websocket.receive_text()
            message_data = json.loads(data)

            receiver_id = message_data.get("receiver_id")
            content = message_data.get("content")
            message_type = message_data.get("type", "text")

            if not receiver_id or not content:
                await websocket.send_json({"error": "receiver_id et content sont requis"})
                continue

            # 4. Sauvegarder en base de données
            async with AsyncSessionLocal() as db:
                try:
                    new_message = await send_message(
                        db, user_id, receiver_id, content, message_type
                    )

                    message_payload = {
                        "id": new_message.id,
                        "sender_id": user_id,
                        "receiver_id": receiver_id,
                        "content": content,
                        "type": message_type,
                        "created_at": str(new_message.created_at)
                    }

                    # 5. Envoyer au destinataire si connecté
                    await manager.send_to_user(receiver_id, message_payload)

                    # 6. Confirmer à l'expéditeur
                    await websocket.send_json({
                        **message_payload,
                        "status": "sent"
                    })

                except Exception as e:
                    await websocket.send_json({"error": str(e)})

    except WebSocketDisconnect:
        manager.disconnect(user_id)

# ----------------------------------------
# LISTE DES CONVERSATIONS
# ----------------------------------------

@router.get("/conversations", status_code=status.HTTP_200_OK)
async def get_my_conversations(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Retourne toutes les conversations"""
    user = await get_current_user(token, db)
    return await get_conversations(db, user.id)

# ----------------------------------------
# RÉCUPÉRER UNE CONVERSATION
# ----------------------------------------

@router.get("/{other_id}", status_code=status.HTTP_200_OK)
async def get_chat(
    other_id: int,
    token: str,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Retourne les messages d'une conversation"""
    user = await get_current_user(token, db)
    return await get_conversation(db, user.id, other_id, limit, offset)

# ----------------------------------------
# MARQUER COMME LU
# ----------------------------------------

@router.put("/{other_id}/read", status_code=status.HTTP_200_OK)
async def read_messages(
    other_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Marque les messages d'une conversation comme lus"""
    user = await get_current_user(token, db)
    return await mark_as_read(db, user.id, other_id)

# ----------------------------------------
# SUPPRIMER UN MESSAGE
# ----------------------------------------

@router.delete("/{message_id}", status_code=status.HTTP_200_OK)
async def remove_message(
    message_id: int,
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Supprime un message"""
    user = await get_current_user(token, db)
    return await delete_message(db, user.id, message_id)