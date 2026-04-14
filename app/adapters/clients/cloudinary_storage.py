import logging
from io import BytesIO

import cloudinary
import cloudinary.api
import cloudinary.uploader

from app.core.constants import AVATAR_DIMENSION
from app.core.ports.image_storage import ImageStoragePort
from app.infrastructure.config import settings

logger = logging.getLogger(__name__)

AVATAR_FOLDER = "avatars"

cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)


class CloudinaryStorage(ImageStoragePort):
    def upload_avatar(self, file_data: bytes, public_id: str) -> str:
        result = cloudinary.uploader.upload(
            BytesIO(file_data),
            folder=AVATAR_FOLDER,
            public_id=public_id,
            transformation=[
                {
                    "width": AVATAR_DIMENSION,
                    "height": AVATAR_DIMENSION,
                    "crop": "fill",
                    "gravity": "face",
                }
            ],
            resource_type="image",
            overwrite=True,
            invalidate=True,
        )
        return result["secure_url"]

    def delete_avatar(self, public_id: str) -> None:
        try:
            cloudinary.uploader.destroy(public_id, resource_type="image")
        except Exception:
            logger.warning("Failed to delete avatar %s from Cloudinary", public_id)


__all__ = ["CloudinaryStorage"]
