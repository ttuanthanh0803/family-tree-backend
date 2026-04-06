import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.errors import ApplicationError

logger = logging.getLogger(__name__)


class AppException(Exception):  # noqa: N818
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class MemberNotFoundException(AppException):
    def __init__(self, message: str = "Member not found"):
        super().__init__(message=message, status_code=404)


class PhoneAlreadyRegisteredException(AppException):
    def __init__(self, message: str = "Phone already registered"):
        super().__init__(message=message, status_code=400)


class UserNotFoundException(AppException):
    def __init__(self, message: str = "User not found"):
        super().__init__(message=message, status_code=404)


class UserAlreadyExistsException(AppException):
    def __init__(self, message: str = "User already exists"):
        super().__init__(message=message, status_code=400)


class InvalidCredentialsException(AppException):
    def __init__(self, message: str = "Incorrect phone number or password"):
        super().__init__(message=message, status_code=401)


class InactiveUserException(AppException):
    def __init__(self, message: str = "Inactive user"):
        super().__init__(message=message, status_code=400)


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message=message, status_code=403)


class RelationshipNotFoundException(AppException):
    def __init__(self, message: str = "Relationship not found"):
        super().__init__(message=message, status_code=404)


class DuplicateRelationshipException(AppException):
    def __init__(self, message: str = "Mối quan hệ này đã tồn tại"):
        super().__init__(message=message, status_code=409)


class NotificationNotFoundException(AppException):
    def __init__(self, message: str = "Notification not found"):
        super().__init__(message=message, status_code=404)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


async def application_error_handler(
    request: Request, exc: ApplicationError
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


def _integrity_error_response(exc: IntegrityError) -> tuple[int, str]:
    detail = str(getattr(exc, "orig", exc)).lower()
    constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    constraint_hint = (constraint_name or detail).lower()

    unique_messages = {
        "ix_users_phone_number": "Phone number already exists",
        "users.phone_number": "Phone number already exists",
        "uq_member_clan_phone": "Phone number is already registered in this clan",
        "uq_clan_user": "User is already a member of this clan",
        "uq_clan_member_link": "This family member is already linked to another user",
        "uq_clan_single_active_owner": "Each clan can only have one active owner",
        "uq_relationship_pair_type": "This relationship already exists",
        "event_members_pkey": "Each member can only be added once to an event",
    }
    for key, message in unique_messages.items():
        if key in constraint_hint or key in detail:
            return 409, message

    if "unique constraint" in detail or "duplicate key value" in detail:
        return 409, "Request conflicts with existing data"
    if "foreign key" in detail:
        return 400, "Request references related data that does not exist"
    if "not-null" in detail or "null value" in detail:
        return 400, "A required field is missing"
    if "check constraint" in detail:
        return 400, "Request violates a database constraint"
    return 400, "Request could not be completed because of a database constraint"


async def integrity_error_handler(
    request: Request, exc: IntegrityError
) -> JSONResponse:
    status_code, detail = _integrity_error_response(exc)
    return JSONResponse(status_code=status_code, content={"detail": detail})


async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled error on %s %s",
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
