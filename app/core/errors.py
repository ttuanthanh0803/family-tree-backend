class ApplicationError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(ApplicationError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class ConflictError(ApplicationError):
    def __init__(self, message: str = "Resource conflict"):
        super().__init__(message, status_code=409)


class BadRequestError(ApplicationError):
    def __init__(self, message: str = "Bad request"):
        super().__init__(message, status_code=400)


class ForbiddenError(ApplicationError):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status_code=403)


class AuthenticationError(ApplicationError):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=401)


class InactiveUserError(ApplicationError):
    def __init__(self, message: str = "Inactive user"):
        super().__init__(message, status_code=400)
