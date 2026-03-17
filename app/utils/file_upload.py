import os
import uuid
from fastapi import UploadFile, HTTPException
from PIL import Image
import aiofiles

ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"]
ALLOWED_VIDEO_TYPES = ["video/mp4", "video/quicktime", "video/webm"]
MAX_IMAGE_SIZE = 5 * 1024 * 1024   # 5 MB
MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50 MB

async def save_image(file: UploadFile, folder: str) -> str:
    """Sauvegarde une image et retourne son chemin"""

    # 1. Vérifier le type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Format image non supporté. Utilise JPG, PNG ou WEBP")

    # 2. Lire le contenu
    contents = await file.read()

    # 3. Vérifier la taille
    if len(contents) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail="Image trop lourde. Maximum 5MB")

    # 4. Créer le dossier si nécessaire
    upload_path = f"uploads/{folder}"
    os.makedirs(upload_path, exist_ok=True)

    # 5. Générer un nom unique
    extension = file.filename.split(".")[-1].lower()
    filename = f"{uuid.uuid4()}.{extension}"
    filepath = f"{upload_path}/{filename}"

    # 6. Sauvegarder le fichier
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(contents)

    # 7. Redimensionner avec Pillow si trop grande
    with Image.open(filepath) as img:
        if img.width > 1080 or img.height > 1080:
            img.thumbnail((1080, 1080))
            img.save(filepath, optimize=True, quality=85)

    return filepath

async def save_video(file: UploadFile, folder: str) -> str:
    """Sauvegarde une vidéo et retourne son chemin"""

    if file.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(status_code=400, detail="Format vidéo non supporté. Utilise MP4, MOV ou WEBM")

    contents = await file.read()

    if len(contents) > MAX_VIDEO_SIZE:
        raise HTTPException(status_code=400, detail="Vidéo trop lourde. Maximum 50MB")

    upload_path = f"uploads/{folder}"
    os.makedirs(upload_path, exist_ok=True)

    extension = file.filename.split(".")[-1].lower()
    filename = f"{uuid.uuid4()}.{extension}"
    filepath = f"{upload_path}/{filename}"

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(contents)

    return filepath

def delete_file(filepath: str):
    """Supprime un fichier si il existe"""
    if filepath and os.path.exists(filepath):
        os.remove(filepath)