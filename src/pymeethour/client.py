"""The Meet Hour API client."""

import dataclasses
from typing import Any, Dict, Mapping, Optional, Tuple, Union

import requests

from . import _multipart
from ._catalogue import ARRAY_FIELDS, ENDPOINTS_BY_NAME, Endpoint
from ._modules import MODULE_CLASSES, ClientMethods, _Module
from .errors import MeetHourApiError, MeetHourNetworkError, MeetHourValidationError
from .models import RequestData
from .version import __version__
from .webinar import to_plain

DEFAULT_BASE_URL = "https://api.meethour.io"
DEFAULT_API_VERSION = "v1.2"
DEFAULT_TIMEOUT = 30.0

# Endpoints that must answer with an access_token.
_TOKEN_ENDPOINTS = ("login", "refreshToken")


def _to_dict(request: RequestData) -> Dict[str, Any]:
    """Turn any supported request value into a plain dict (a copy)."""
    if request is None:
        return {}
    if isinstance(request, Mapping):
        return dict(request)
    to_dict = getattr(request, "to_dict", None)
    if callable(to_dict):
        return dict(to_dict())
    prepare = getattr(request, "prepare", None)  # the classes in pymeethour.type
    if callable(prepare):
        return dict(prepare())
    if dataclasses.is_dataclass(request) and not isinstance(request, type):
        return {k: v for k, v in dataclasses.asdict(request).items() if v is not None}
    raise TypeError(
        "Request must be a dict, a pymeethour.models request, or an object with "
        "prepare(); got {}".format(type(request).__name__)
    )


class MeetHourClient(ClientMethods):
    """Client for the Meet Hour REST API (v1.2).

    Every endpoint is available grouped by module (``client.meetings.schedule_meeting``)
    and flat (``client.schedule_meeting``). Each method takes a dict, a dataclass from
    :mod:`pymeethour.models`, keyword arguments, or a mix, and returns the decoded JSON.

    Args:
        access_token: Bearer token for authenticated calls. ``login()`` and
            ``refresh_token()`` set it for you.
        base_url: API host, default ``https://api.meethour.io``.
        api_version: Version segment for versioned endpoints, default ``v1.2``.
        timeout: Request timeout in seconds, default 30. A ``(connect, read)``
            tuple works too, as in ``requests``.
        client_id: OAuth client id; used by ``login``/``refresh_token``/``forgot_password``
            when the request does not carry one, and for auto-refresh.
        client_secret: OAuth client secret (same use as ``client_id``).
        refresh_token: Refresh token for auto-refresh. With it and the client
            credentials, a 401 triggers one token refresh and one retry.
        session: A ``requests.Session`` (or compatible object) to send requests with.
        auto_refresh: Set to False to turn off the refresh-and-retry on 401.
        user_agent: Override the ``User-Agent`` header.

    All state lives on the instance, so several clients (different hosts, accounts
    or tokens) can be used side by side.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        api_version: str = DEFAULT_API_VERSION,
        timeout: Union[float, Tuple[float, float], None] = DEFAULT_TIMEOUT,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        refresh_token: Optional[str] = None,
        session: Optional[requests.Session] = None,
        auto_refresh: bool = True,
        user_agent: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.api_version = (api_version or DEFAULT_API_VERSION).strip("/")
        self.timeout = timeout
        self.client_id = client_id
        self.client_secret = client_secret
        self.auto_refresh = auto_refresh
        self.user_agent = user_agent or "meethour-python-sdk/{}".format(__version__)
        self.session = session if session is not None else requests.Session()
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._modules: Dict[str, _Module] = {
            name: cls(self) for name, cls in MODULE_CLASSES.items()
        }

    def __repr__(self) -> str:
        return "<{} base_url={!r} api_version={!r}>".format(
            type(self).__name__, self.base_url, self.api_version
        )

    # ------------------------------------------------------------------ tokens

    @property
    def access_token(self) -> Optional[str]:
        """The bearer token sent with authenticated calls."""
        return self._access_token

    @access_token.setter
    def access_token(self, value: Optional[str]) -> None:
        self._access_token = value

    @property
    def stored_refresh_token(self) -> Optional[str]:
        """The refresh token used by ``refresh_token()`` and auto-refresh."""
        return self._refresh_token

    @stored_refresh_token.setter
    def stored_refresh_token(self, value: Optional[str]) -> None:
        self._refresh_token = value

    def set_tokens(self, access_token: Optional[str], refresh_token: Optional[str] = None) -> None:
        """Set the access token and, if given, the refresh token."""
        self._access_token = access_token
        if refresh_token is not None:
            self._refresh_token = refresh_token

    # ------------------------------------------------------------- generic call

    def call(self, name: str, request: RequestData = None, **fields: Any) -> Any:
        """Call any catalogue endpoint by its catalogue name (e.g. ``"scheduleMeeting"``)."""
        return self._request_endpoint(name, request, fields)

    def build_url(self, endpoint: Endpoint) -> str:
        """Full URL of an endpoint for this client's base URL and API version."""
        path = endpoint.path.lstrip("/")
        if endpoint.versioned:
            return "{}/api/{}/{}".format(self.base_url, self.api_version, path)
        return "{}/{}".format(self.base_url, path)

    def _request_endpoint(
        self,
        name: str,
        request: RequestData,
        fields: Dict[str, Any],
        token: Optional[str] = None,
        validate: bool = True,
    ) -> Any:
        try:
            endpoint = ENDPOINTS_BY_NAME[name]
        except KeyError:
            raise ValueError("Unknown Meet Hour endpoint: {}".format(name)) from None

        body = _to_dict(request)
        body.update(fields)
        self._apply_defaults(endpoint, body)
        self._normalise(endpoint, body)

        if validate:
            missing = [f for f in endpoint.required if body.get(f) is None]
            if missing:
                raise MeetHourValidationError(name, missing)

        # Nested request models (questions, landing page, price...) become plain data;
        # file fields are left as they are for the multipart encoder.
        body = {k: (v if k in endpoint.multipart else to_plain(v)) for k, v in body.items()}

        result = self._send(endpoint, body, token=token)
        if name in ("login", "refreshToken") and isinstance(result, dict):
            if result.get("access_token"):
                self._access_token = result["access_token"]
            if result.get("refresh_token"):
                self._refresh_token = result["refresh_token"]
        return result

    def _apply_defaults(self, endpoint: Endpoint, body: Dict[str, Any]) -> None:
        needed = set(endpoint.required) | set(endpoint.optional)
        if "client_id" in needed and body.get("client_id") is None and self.client_id:
            body["client_id"] = self.client_id
        if "client_secret" in needed and body.get("client_secret") is None and self.client_secret:
            body["client_secret"] = self.client_secret
        if endpoint.name == "login":
            body.setdefault("grant_type", "password")
        elif endpoint.name == "refreshToken":
            body.setdefault("grant_type", "refresh_token")
            if body.get("refresh_token") is None and self._refresh_token:
                body["refresh_token"] = self._refresh_token

    @staticmethod
    def _normalise(endpoint: Endpoint, body: Dict[str, Any]) -> None:
        # Fields the API takes as arrays (weeklyWeekDays, contact_id on the
        # group calls); accept a single value too.
        for name in ARRAY_FIELDS.get(endpoint.name, ()):
            value = body.get(name)
            if value is not None and not isinstance(value, (list, tuple)):
                body[name] = [value]

    def _headers(self, endpoint: Endpoint, token: Optional[str]) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
        }
        bearer = token if token is not None else (self._access_token if endpoint.auth else None)
        if bearer:
            headers["Authorization"] = "Bearer " + bearer
        return headers

    def _can_refresh(self) -> bool:
        return bool(self.auto_refresh and self._refresh_token and self.client_id and self.client_secret)

    def _send(
        self,
        endpoint: Endpoint,
        body: Dict[str, Any],
        token: Optional[str] = None,
        allow_refresh: bool = True,
        _positions: Optional[Dict[int, int]] = None,
    ) -> Any:
        url = self.build_url(endpoint)
        headers = self._headers(endpoint, token)
        kwargs: Dict[str, Any] = {"headers": headers, "timeout": self.timeout}
        positions: Dict[int, int] = {} if _positions is None else _positions
        multipart = _multipart.has_file(endpoint.multipart, body)
        try:
            with _multipart.file_parts(endpoint.multipart if multipart else (), body, positions) as files:
                if multipart:
                    # requests sets the multipart Content-Type with its boundary.
                    del headers["Content-Type"]
                    kwargs["data"] = _multipart.form_fields(body, skip=endpoint.multipart)
                    kwargs["files"] = files
                elif endpoint.http.upper() != "GET":
                    kwargs["json"] = body
                elif body:
                    kwargs["params"] = body
                response = self.session.request(endpoint.http.upper(), url, **kwargs)
        except requests.RequestException as exc:
            raise MeetHourNetworkError(
                "{} {} failed: {}".format(endpoint.http, url, exc), cause=exc
            ) from exc

        if (
            response.status_code == 401
            and allow_refresh
            and endpoint.auth
            and token is None
            and self._can_refresh()
        ):
            self._request_endpoint("refreshToken", None, {})
            return self._send(endpoint, body, token=None, allow_refresh=False, _positions=positions)

        return self._handle_response(
            response,
            token_endpoint=endpoint.name in _TOKEN_ENDPOINTS,
            text_response=endpoint.response == "text",
        )

    @staticmethod
    def _response_text(response: requests.Response) -> str:
        # requests assumes ISO-8859-1 for text/* without a charset; the API sends UTF-8.
        if "charset=" in (response.headers.get("Content-Type") or "").lower():
            return response.text or ""
        return (response.content or b"").decode("utf-8", errors="replace")

    @classmethod
    def _handle_response(
        cls,
        response: requests.Response,
        token_endpoint: bool = False,
        text_response: bool = False,
    ) -> Any:
        text = cls._response_text(response)
        data: Any
        if text.strip():
            try:
                data = response.json()
            except ValueError:
                data = text
        else:
            data = {}

        if response.status_code >= 400:
            raise MeetHourApiError.from_body(response.status_code, data, response.reason or "")
        if text_response:
            # CSV and other non-JSON bodies come back as a string; a JSON error body
            # with "success": false still raises.
            if isinstance(data, dict) and data.get("success") is False:
                raise MeetHourApiError.from_body(response.status_code, data, "Request failed")
            return text
        if isinstance(data, str):
            raise MeetHourApiError(
                status=response.status_code,
                message="The API did not return JSON",
                body=data,
            )
        if isinstance(data, dict) and data.get("success") is False:
            raise MeetHourApiError.from_body(response.status_code, data, "Request failed")
        if token_endpoint and not (isinstance(data, dict) and data.get("access_token")):
            # oauth/token answers wrong credentials with HTTP 200 and {"error": ...}.
            raise MeetHourApiError.from_body(response.status_code, data, "No access_token in the response")
        return data


__all__ = ["MeetHourClient", "DEFAULT_BASE_URL", "DEFAULT_API_VERSION", "DEFAULT_TIMEOUT"]
