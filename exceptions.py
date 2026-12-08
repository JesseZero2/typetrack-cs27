
# TypeTrack - CS-27
# Custom application exceptions
# ELEC4 Python Case Study Project
# AccessDenied extension: John Nicole Adolfo
# Date: December 8, 2026


class ApiError(Exception):
    """Represents a controlled application error."""

    def __init__(self, message, code, status=400):
        super().__init__(message)

        self.message = message
        self.code = code
        self.status = status


class AccessDenied(ApiError):
    """Represents forbidden or inaccessible resources."""

    def __init__(
        self,
        message="Access denied.",
        code="access_denied",
        status=403
    ):
        super().__init__(message, code, status)
