from typing import Protocol


class ImageStoragePort(Protocol):
    def upload_avatar(self, file_data: bytes, public_id: str) -> str:
        """Upload an avatar image and return its public URL."""
        ...

    def delete_avatar(self, public_id: str) -> None:
        """Delete an avatar image by its public ID."""
        ...
