# TypeTrack - CS-27
# Custom application exceptions
# ELEC4 Python Case Study Project


class ApiError(Exception):
    """Represents a controlled application error."""

    def __init__(self, message, code, status=400):
        super().__init__(message)

        self.message = message
        self.code = code
        self.status = status
