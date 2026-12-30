from app.models.errors import ErrorCode


class AppError(Exception):
    """An expected failure that the caller should be told about."""

    def __init__(self, code: ErrorCode, message: str):
        super().__init__(message)
        self.code = code
        self.message = message
