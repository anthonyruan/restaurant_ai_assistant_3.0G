class ServiceError(Exception):
    """An upstream service failed. The message is safe to show to the user."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.message = message
        self.status = status
