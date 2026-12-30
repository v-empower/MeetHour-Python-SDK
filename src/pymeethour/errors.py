"""Exceptions raised by the Meet Hour SDK."""

from typing import Any, List, Optional


class MeetHourError(Exception):
    """Base class for every error raised by this SDK."""


class MeetHourValidationError(MeetHourError, ValueError):
    """A request is missing required fields; raised before anything is sent."""

    def __init__(self, endpoint: str, missing: List[str]) -> None:
        self.endpoint = endpoint
        self.missing = list(missing)
        super().__init__(
            "{} is missing required field(s): {}".format(endpoint, ", ".join(self.missing))
        )


class MeetHourNetworkError(MeetHourError):
    """The request could not be completed (DNS, connection, timeout, TLS...).

    The underlying exception is available as ``cause`` (and ``__cause__``).
    """

    def __init__(self, message: str, cause: Optional[BaseException] = None) -> None:
        self.cause = cause
        super().__init__(message)


class MeetHourApiError(MeetHourError):
    """The API answered with HTTP >= 400, or with ``"success": false``.

    Attributes:
        status: HTTP status code.
        code: ``code`` from the response body, if any.
        message: ``message`` from the response body (or the best available text).
        errors: validation errors from the response body, if any.
        body: the decoded response body (or raw text when it is not JSON).
    """

    def __init__(
        self,
        status: int,
        message: str,
        code: Any = None,
        errors: Any = None,
        body: Any = None,
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.errors = errors
        self.body = body
        super().__init__(message)

    def __str__(self) -> str:
        text = "HTTP {}: {}".format(self.status, self.message)
        if self.code is not None and self.code != self.status:
            text += " (code {})".format(self.code)
        return text

    @classmethod
    def from_body(cls, status: int, body: Any, reason: str = "") -> "MeetHourApiError":
        message = reason or "Request failed"
        code = None
        errors = None
        if isinstance(body, dict):
            for key in ("error_description", "message", "error"):
                value = body.get(key)
                if isinstance(value, str) and value:
                    message = value
                    break
            code = body.get("code")
            errors = body.get("errors")
        elif isinstance(body, str) and body.strip():
            message = body.strip()[:500]
        return cls(status=status, message=message, code=code, errors=errors, body=body)


__all__ = [
    "MeetHourError",
    "MeetHourValidationError",
    "MeetHourNetworkError",
    "MeetHourApiError",
    "MeetHourException",
]

# Convenience alias matching the name used by the other Meet Hour SDKs.
MeetHourException = MeetHourApiError
