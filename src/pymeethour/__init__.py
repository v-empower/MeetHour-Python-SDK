"""Meet Hour Python SDK.

Quick start::

    from pymeethour import MeetHourClient

    client = MeetHourClient(client_id="...", client_secret="...")
    client.login(username="you@example.com", password="...")
    meeting = client.meetings.schedule_meeting(
        meeting_name="Weekly sync", passcode="123456", meeting_date="25-12-2026",
        meeting_time="10:00", meeting_meridiem="AM", duration_hr=1, duration_min=0,
        timezone="UTC",
    )
"""

from . import models, webinar
from ._catalogue import ENDPOINTS, ENDPOINTS_BY_NAME, Endpoint
from .client import DEFAULT_API_VERSION, DEFAULT_BASE_URL, DEFAULT_TIMEOUT, MeetHourClient
from .errors import (
    MeetHourApiError,
    MeetHourError,
    MeetHourException,
    MeetHourNetworkError,
    MeetHourValidationError,
)
from .services.apiServices import MHApiService
from .version import __version__
from .webhook import WebhookEvent, compute_signature, parse_event, verify_signature

__all__ = [
    "MeetHourClient",
    "MHApiService",
    "MeetHourError",
    "MeetHourApiError",
    "MeetHourException",
    "MeetHourNetworkError",
    "MeetHourValidationError",
    "ENDPOINTS",
    "ENDPOINTS_BY_NAME",
    "Endpoint",
    "DEFAULT_BASE_URL",
    "DEFAULT_API_VERSION",
    "DEFAULT_TIMEOUT",
    "WebhookEvent",
    "compute_signature",
    "parse_event",
    "verify_signature",
    "models",
    "webinar",
    "__version__",
]
