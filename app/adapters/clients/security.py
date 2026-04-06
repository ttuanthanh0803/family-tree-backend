from jose import JWTError, jwt
from pydantic import ValidationError

from app.core.ports.security import PasswordHasherPort, TokenServicePort
from app.entrypoints.api.schemas.token import TokenPayload
from app.infrastructure.config import settings
from app.infrastructure.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)


class PasswordHasherAdapter(PasswordHasherPort):
    def hash_password(self, password: str) -> str:
        return get_password_hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return verify_password(plain_password, hashed_password)


class JwtTokenServiceAdapter(TokenServicePort):
    def create_access_token(self, subject: str) -> str:
        return create_access_token(subject=subject)

    def decode_subject(self, token: str) -> str | None:
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
            )
            return TokenPayload(**payload).sub
        except (JWTError, ValidationError):
            return None


__all__ = ["JwtTokenServiceAdapter", "PasswordHasherAdapter"]
