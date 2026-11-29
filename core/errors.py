class AppError(Exception):
    status_code = 500
    default_message = "Internal server error"

    def __init__(self, message=None, details=None):
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)

    def to_response(self):
        body = {"message": self.message}
        if self.details:
            body["errors"] = self.details
        return body, self.status_code


class UnauthorizedError(AppError):
    status_code = 401
    default_message = "Unauthorized"


class ValidationError(AppError):
    status_code = 400
    default_message = "Invalid request data"


class NotFoundError(AppError):
    status_code = 404
    default_message = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    default_message = "Resource already exists"
