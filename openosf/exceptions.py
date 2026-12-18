"""Public errors. Messages must not contain request URLs or raw server data."""


class OSFException(RuntimeError):
    def __init__(self, message="OSF operation failed", *, status=None, operation=None,
                 retry_after=None, request_id=None):
        super().__init__(message)
        self.status = self.status_code = status
        self.operation = operation
        self.retry_after = retry_after
        self.request_id = request_id


class FolderExistsException(OSFException):
    def __init__(self, name):
        super().__init__(f"Folder {name} already exists.", status=409, operation="mkdir")


class HTTPError(OSFException):
    """A response was received, but its status was unexpected."""


class UnauthorizedException(HTTPError):
    """Authentication was rejected or could not be established."""


class RateLimitError(HTTPError):
    """The server asked the caller to defer additional requests."""


class PolicyError(OSFException):
    """The requested operation is outside the configured trust or access policy."""


class TransportError(OSFException):
    """Network failure. Completion of a dispatched mutation is unknown."""


class IntegrityError(OSFException):
    """Metadata or bytes could not be verified."""

