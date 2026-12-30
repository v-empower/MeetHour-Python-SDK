"""Webhook signature verification and event parsing.

Meet Hour signs each webhook with HMAC-SHA256 of the raw JSON body, keyed with the
webhook signing secret from the developer portal, and sends the hex digest in the
``X-Signature`` header.
"""

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Union

EVENT_TYPES = ("join_meeting", "exit_meeting", "save_meeting_recording")
SIGNATURE_HEADER = "X-Signature"

Body = Union[str, bytes, bytearray]


def _as_bytes(value: Body) -> bytes:
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    return value.encode("utf-8")


def compute_signature(raw_body: Body, secret: Union[str, bytes]) -> str:
    """Hex HMAC-SHA256 of ``raw_body`` keyed with ``secret``."""
    return hmac.new(_as_bytes(secret), _as_bytes(raw_body), hashlib.sha256).hexdigest()


def verify_signature(raw_body: Body, signature: Optional[str], secret: Union[str, bytes]) -> bool:
    """True if ``signature`` (the ``X-Signature`` header) matches ``raw_body``.

    Pass the body exactly as received, before any JSON decoding. The comparison
    runs in constant time. A missing signature or secret returns False.
    """
    if not signature or not secret:
        return False
    expected = compute_signature(raw_body, secret)
    return hmac.compare_digest(expected, signature.strip().lower())


@dataclass
class WebhookEvent:
    """A decoded webhook delivery."""

    event_type: Optional[str]
    event_id: Optional[str]
    timestamp: Optional[str]
    data: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def is_known(self) -> bool:
        """True for the event types Meet Hour documents."""
        return self.event_type in EVENT_TYPES

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type,
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "data": self.data,
        }


def parse_event(raw_body: Union[Body, Dict[str, Any]]) -> WebhookEvent:
    """Decode a webhook body into a :class:`WebhookEvent`.

    Raises ``ValueError`` if the body is not a JSON object.
    """
    if isinstance(raw_body, dict):
        payload: Any = raw_body
    else:
        text = raw_body.decode("utf-8") if isinstance(raw_body, (bytes, bytearray)) else raw_body
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError("Webhook body is not valid JSON: {}".format(exc)) from exc
    if not isinstance(payload, dict):
        raise ValueError("Webhook body must be a JSON object")
    data = payload.get("data")
    return WebhookEvent(
        event_type=payload.get("event_type"),
        event_id=payload.get("event_id"),
        timestamp=payload.get("timestamp"),
        data=data if isinstance(data, dict) else {},
        raw=payload,
    )


__all__ = [
    "EVENT_TYPES",
    "SIGNATURE_HEADER",
    "WebhookEvent",
    "compute_signature",
    "verify_signature",
    "parse_event",
]
