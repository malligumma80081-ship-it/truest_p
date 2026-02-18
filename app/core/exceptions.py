from typing import Any, Dict, Optional

class AppException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 400,
        details: Optional[Any] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details

class EntityNotFoundException(AppException):
    def __init__(self, entity_name: str, entity_id: Any):
        super().__init__(
            message=f"{entity_name} with id {entity_id} not found",
            status_code=404
        )

class UnauthorizedException(AppException):
    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(
            message=message,
            status_code=401
        )

class ForbiddenException(AppException):
    def __init__(self, message: str = "Not enough privileges"):
        super().__init__(
            message=message,
            status_code=403
        )
