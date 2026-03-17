from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.routes.users import get_current_user
from app.services.ai_service import get_suggestions, analyze_profile

router = APIRouter(prefix="/ai", tags=["Intelligence Artificielle"])

@router.get("/suggestions", status_code=status.HTTP_200_OK)
async def suggestions(
    token: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """Retourne les profils suggérés par l'IA"""
    user = await get_current_user(token, db)
    return await get_suggestions(db, user, limit)

@router.get("/analyze", status_code=status.HTTP_200_OK)
async def analyze(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Analyse le profil et donne des conseils"""
    user = await get_current_user(token, db)
    return await analyze_profile(db, user)