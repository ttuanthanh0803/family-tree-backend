class AppException(Exception):
    """Base class for all application exceptions."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class MemberNotFoundException(AppException):
    def __init__(self, message: str = "Member not found"):
        super().__init__(message=message, status_code=404)

class PhoneAlreadyRegisteredException(AppException):
    def __init__(self, message: str):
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
