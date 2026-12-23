"""Backwards-compatible ``MHApiService``.

``MHApiService`` is now a thin subclass of :class:`pymeethour.MeetHourClient` and is
deprecated: new code should use ``MeetHourClient``. Its 1.0.x methods keep their
old signatures (``method(token, type_object)``) and still work; every new endpoint
is also available on it.

Differences from 1.0.x: errors raise :class:`pymeethour.MeetHourApiError` or
:class:`pymeethour.MeetHourNetworkError` instead of being printed and returning
``None``, and the base URL is per instance (``MHApiService(base_url=...)``).
"""

import warnings
from typing import Any, Dict, Optional

from .._catalogue import ENDPOINTS_BY_NAME
from ..client import DEFAULT_API_VERSION, DEFAULT_BASE_URL, DEFAULT_TIMEOUT, MeetHourClient, _to_dict

# 1.0.x endpoint keys -> catalogue names.
LEGACY_ENDPOINTS: Dict[str, str] = {
    "login": "login",
    "add_contact": "addContact",
    "contacts": "listContacts",
    "edit_contact": "editContact",
    "edit_meeting": "editMeeting",
    "generate_jwt": "generateJwt",
    "schedule_meeting": "scheduleMeeting",
    "completed_meetings": "completedMeetings",
    "missed_meetings": "missedMeetings",
    "archive_meetings": "archiveMeeting",
    "upcoming_meetings": "upcomingMeetings",
    "view_meetings": "viewMeeting",
    "recordings_list": "listRecordings",
    "time_zone": "getTimezones",
    "user_details": "getUserDetails",
    "refresh_token": "refreshToken",
}


class MHApiService(MeetHourClient):
    """Deprecated alias of :class:`pymeethour.MeetHourClient` with the 1.0.x methods.

    On this class ``contacts`` is the 1.0.x method (list contacts), so the contacts
    module is ``service.contacts_module`` here; on ``MeetHourClient`` it is
    ``client.contacts``.
    """

    # Kept for code that read these; each instance uses its own base_url/api_version.
    BASE_URL = DEFAULT_BASE_URL
    API_VERSION = DEFAULT_API_VERSION
    # Seconds each request waits; change it per instance with MHApiService(timeout=...)
    # (a number, or a (connect, read) tuple, as in requests).
    DEFAULT_TIMEOUT = DEFAULT_TIMEOUT

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        warnings.warn(
            "MHApiService is deprecated; use pymeethour.MeetHourClient instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(*args, **kwargs)
        self.http_client = self.session

    # --------------------------------------------------------- 1.0.x helpers

    def api_endpoint_url(self, endpoint: str) -> Optional[str]:
        """URL for a 1.0.x endpoint key (``"login"``, ``"schedule_meeting"``...)."""
        name = LEGACY_ENDPOINTS.get(endpoint)
        return self.build_url(ENDPOINTS_BY_NAME[name]) if name else None

    def substitute_path_parameter(self, endpoint: str, path_parm: Any) -> str:
        return endpoint

    def get_headers(self, token: str) -> Dict[str, str]:
        if token:
            return {"content-type": "application/json", "Authorization": "Bearer " + token}
        return {"content-type": "application/json"}

    def post_fetch(self, token: str, endpoint: str, body: Any, path_param: Any = None) -> Any:
        """Send ``body`` to a 1.0.x endpoint key with ``token``. Raises on errors."""
        name = LEGACY_ENDPOINTS.get(endpoint)
        if name is None:
            raise ValueError("Unknown endpoint: {}".format(endpoint))
        return self._legacy(name, token, body)

    def _legacy(self, name: str, token: Optional[str], request: Any) -> Any:
        # 1.0.x sent whatever the type object prepared, with no client-side checks.
        return self._request_endpoint(name, request, {}, token=token or "", validate=False)

    @property
    def contacts_module(self) -> Any:
        """The contacts module (``MeetHourClient.contacts``)."""
        return self._modules["contacts"]

    # ---------------------------------------------- 1.0.x methods (deprecated)
    # Methods whose names are also new flat methods accept both call styles:
    # ``(token, type_object)`` as in 1.0.x, or ``(request=None, **fields)``.

    def add_contact(self, token: Any = None, add_contact_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("addContact", token, add_contact_object)
        return super().add_contact(token, **fields)

    def contacts(self, token: str, contacts_object: Any) -> Any:  # type: ignore[override]
        return self._legacy("listContacts", token, contacts_object)

    def edit_contact(self, token: Any = None, edit_contact_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("editContact", token, edit_contact_object)
        return super().edit_contact(token, **fields)

    def edit_meeting(self, token: Any = None, edit_meeting_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("editMeeting", token, edit_meeting_object)
        return super().edit_meeting(token, **fields)

    def generate_jwt(self, token: Any = None, generate_jwt_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("generateJwt", token, generate_jwt_object)
        return super().generate_jwt(token, **fields)

    def schedule_meeting(self, token: Any = None, schedule_meeting_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("scheduleMeeting", token, schedule_meeting_object)
        return super().schedule_meeting(token, **fields)

    def completed_meetings(self, token: Any = None, completed_meetings_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("completedMeetings", token, completed_meetings_object)
        return super().completed_meetings(token, **fields)

    def missed_meetings(self, token: Any = None, missed_meetings_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("missedMeetings", token, missed_meetings_object)
        return super().missed_meetings(token, **fields)

    def archive_meetings(self, token: str, archive_meetings_object: Any) -> Any:
        return self._legacy("archiveMeeting", token, archive_meetings_object)

    def upcoming_meetings(self, token: Any = None, upcoming_meetings_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str):
            return self._legacy("upcomingMeetings", token, upcoming_meetings_object)
        return super().upcoming_meetings(token, **fields)

    def view_meetings(self, token: str, view_meetings_object: Any) -> Any:
        return self._legacy("viewMeeting", token, view_meetings_object)

    def recordings_list(self, token: str, recordings_list_object: Any) -> Any:
        return self._legacy("listRecordings", token, recordings_list_object)

    def refresh_token(self, token: Any = None, refresh_token_object: Any = None, **fields: Any) -> Any:  # type: ignore[override]
        if isinstance(token, str) or refresh_token_object is not None:
            return self._request_endpoint(
                "refreshToken", _to_dict(refresh_token_object), {}, token=token or "", validate=False
            )
        return super().refresh_token(token, **fields)

    def time_zone(self, token: str, timezone_object: Any = None) -> Any:
        return self._legacy("getTimezones", token, timezone_object)

    def user_details(self, token: str, userdetails_object: Any = None) -> Any:
        return self._legacy("getUserDetails", token, userdetails_object)


__all__ = ["MHApiService", "LEGACY_ENDPOINTS"]
