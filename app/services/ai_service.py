from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from datetime import datetime, timezone
from app.models.user import User
from app.models.like import Like
from app.models.block import Block

# ----------------------------------------
# CALCUL DU SCORE DE COMPATIBILITÉ
# ----------------------------------------

def calculate_age(birthdate) -> int:
    """Calcule l'âge depuis la date de naissance"""
    if not birthdate:
        return None
    now = datetime.now(timezone.utc)
    if birthdate.tzinfo is None:
        birthdate = birthdate.replace(tzinfo=timezone.utc)
    age = now.year - birthdate.year
    if (now.month, now.day) < (birthdate.month, birthdate.day):
        age -= 1
    return age

def score_compatibility(current_user: User, candidate: User) -> float:
    """Calcule un score de compatibilité entre 0 et 100"""
    score = 50.0  # Score de base

    # 1. Même ville → +20 points
    if current_user.city and candidate.city:
        if current_user.city.lower() == candidate.city.lower():
            score += 20

    # 2. Même pays → +10 points
    if current_user.country and candidate.country:
        if current_user.country.lower() == candidate.country.lower():
            score += 10

    # 3. Proximité d'âge → jusqu'à +15 points
    current_age = calculate_age(current_user.birthdate)
    candidate_age = calculate_age(candidate.birthdate)
    if current_age and candidate_age:
        age_diff = abs(current_age - candidate_age)
        if age_diff <= 2:
            score += 15
        elif age_diff <= 5:
            score += 10
        elif age_diff <= 10:
            score += 5

    # 4. Profil complet → +5 points
    if candidate.avatar:
        score += 3
    if candidate.bio:
        score += 2

    # 5. Compte vérifié → +5 points
    if candidate.is_verified:
        score += 5

    return min(round(score, 1), 100.0)

# ----------------------------------------
# SUGGESTIONS DE PROFILS
# ----------------------------------------

async def get_suggestions(
    db: AsyncSession,
    current_user: User,
    limit: int = 20
) -> list:
    """Retourne les profils suggérés avec leur score"""

    # 1. Récupérer les IDs déjà likés
    liked_result = await db.execute(
        select(Like.liked_id).where(Like.liker_id == current_user.id)
    )
    liked_ids = {row[0] for row in liked_result.fetchall()}

    # 2. Récupérer les IDs bloqués (dans les deux sens)
    blocked_result = await db.execute(
        select(Block).where(
            or_(
                Block.blocker_id == current_user.id,
                Block.blocked_id == current_user.id
            )
        )
    )
    blocks = blocked_result.scalars().all()
    blocked_ids = set()
    for block in blocks:
        blocked_ids.add(block.blocker_id)
        blocked_ids.add(block.blocked_id)

    # 3. IDs à exclure
    excluded_ids = liked_ids | blocked_ids | {current_user.id}

    # 4. Récupérer les candidats
    result = await db.execute(
        select(User).where(
            and_(
                User.is_active == True,
                User.id.not_in(excluded_ids)
            )
        ).limit(100)
    )
    candidates = result.scalars().all()

    # 5. Calculer le score pour chaque candidat
    scored = []
    for candidate in candidates:
        score = score_compatibility(current_user, candidate)
        scored.append({
            "user_id": candidate.id,
            "username": candidate.username,
            "first_name": candidate.first_name,
            "last_name": candidate.last_name,
            "avatar": candidate.avatar,
            "city": candidate.city,
            "country": candidate.country,
            "bio": candidate.bio,
            "is_verified": candidate.is_verified,
            "compatibility_score": score
        })

    # 6. Trier par score décroissant
    scored.sort(key=lambda x: x["compatibility_score"], reverse=True)

    return scored[:limit]

# ----------------------------------------
# ANALYSE DU PROFIL
# ----------------------------------------

async def analyze_profile(db: AsyncSession, user: User) -> dict:
    """Analyse le profil et donne des conseils pour l'améliorer"""

    suggestions = []
    score = 0

    # Photo de profil
    if user.avatar:
        score += 25
    else:
        suggestions.append("Ajoute une photo de profil pour obtenir 3x plus de likes !")

    # Bio
    if user.bio and len(user.bio) > 20:
        score += 20
    else:
        suggestions.append("Écris une bio de plus de 20 caractères pour te démarquer")

    # Ville
    if user.city:
        score += 15
    else:
        suggestions.append("Ajoute ta ville pour être suggéré aux personnes près de toi")

    # Date de naissance
    if user.birthdate:
        score += 15
    else:
        suggestions.append("Ajoute ta date de naissance pour des suggestions d'âge compatibles")

    # Genre
    if user.gender:
        score += 10
    else:
        suggestions.append("Indique ton genre pour de meilleures suggestions")

    # Photo de couverture
    if user.cover_photo:
        score += 10
    else:
        suggestions.append("Ajoute une photo de couverture pour personnaliser ton profil")

    # Compte vérifié
    if user.is_verified:
        score += 5
    else:
        suggestions.append("Vérifie ton email pour obtenir le badge de vérification")

    return {
        "profile_score": score,
        "max_score": 100,
        "level": "Excellent 🌟" if score >= 80 else "Bien 👍" if score >= 50 else "À améliorer 💪",
        "suggestions": suggestions
    }