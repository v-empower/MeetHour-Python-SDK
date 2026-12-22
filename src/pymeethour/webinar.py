"""Typed pieces of the webinar registration settings.

Use them in ``client.webinars.update_registration(...)`` and in the ``registration``
field of ``client.webinars.schedule_webinar(...)``. Every field defaults to ``None``
and ``None`` fields are not sent, so a partial update only changes what you set.
Plain dicts and lists work everywhere too.

Example::

    from pymeethour.webinar import RegistrationQuestion, WebinarPrice

    client.webinars.update_registration(
        room="MHR123",
        mode="page",
        capacity=200,
        questions=[RegistrationQuestion("Company size", type="select",
                                        options=["1-10", "11-50", "50+"])],
        price=WebinarPrice(amount=19.99, currency="usd"),
        reminders=[1440, 60],
        banner="banner.png",  # a path, an open file or bytes; sent as multipart
    )
"""

import dataclasses
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional

# Allowed values, for reference (the server validates them).
REGISTRATION_MODES = ("none", "page", "external")
FIELD_STATES = ("off", "optional", "required")
QUESTION_TYPES = ("text", "textarea", "number", "select", "checkbox")
MEDIA_KINDS = ("image", "photo", "video")
REMINDER_OFFSETS = (1440, 60, 15)  # minutes before the start
PARTICIPANT_ROLES = ("moderator", "panelist", "presenter", "participant", "visitor")


def to_plain(value: Any) -> Any:
    """Turn request values (dataclasses included, at any depth) into JSON-ready data.

    Dataclass fields that are ``None`` are dropped; ``None`` inside a dict or list is
    kept, so ``{"price": None}`` still sends ``null``.
    """
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict) and not isinstance(value, type):
        return to_plain(to_dict())
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            f.name: to_plain(getattr(value, f.name))
            for f in dataclasses.fields(value)
            if getattr(value, f.name) is not None
        }
    if isinstance(value, Mapping):
        return {k: to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return value


class _Part:
    """Base: ``to_dict()`` drops ``None`` fields and merges ``extra``."""

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for f in dataclasses.fields(self):  # type: ignore[arg-type]
            if f.name == "extra":
                continue
            value = getattr(self, f.name)
            if value is not None:
                out[f.name] = to_plain(value)
        out.update(to_plain(getattr(self, "extra", None) or {}))
        return out


@dataclass
class RegistrationFields(_Part):
    """Standard registration form fields: each ``"off"``, ``"optional"`` or ``"required"``."""

    phone: Optional[str] = None
    org: Optional[str] = None
    job_title: Optional[str] = None
    country: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RegistrationQuestion(_Part):
    """A custom question on the registration form."""

    label: str
    type: str = "text"  # text | textarea | number | select | checkbox
    required: Optional[bool] = None
    options: Optional[List[str]] = None  # for select
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgendaItem(_Part):
    time: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    speaker: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Speaker(_Part):
    name: Optional[str] = None
    title: Optional[str] = None
    company: Optional[str] = None
    bio: Optional[str] = None
    photo: Optional[str] = None  # URL, e.g. from upload_registration_media(kind="photo")
    link: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LandingHost(_Part):
    title: Optional[str] = None
    bio: Optional[str] = None
    photo: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FaqItem(_Part):
    q: Optional[str] = None
    a: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LandingPage(_Part):
    """The registration landing page. Only the fields you set are changed."""

    hero_mode: Optional[str] = None
    video_url: Optional[str] = None
    tagline: Optional[str] = None
    about: Optional[str] = None
    agenda: Optional[List[AgendaItem]] = None
    speakers: Optional[List[Speaker]] = None
    host: Optional[LandingHost] = None
    expect: Optional[List[str]] = None
    faq: Optional[List[FaqItem]] = None
    refund_note: Optional[str] = None
    show_agenda: Optional[bool] = None
    show_faq: Optional[bool] = None
    show_share: Optional[bool] = None
    show_countdown: Optional[bool] = None
    show_count: Optional[bool] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WebinarPrice(_Part):
    """A registration price. ``amount`` is in major units (19.99, not 1999).

    To remove the price, send ``price=None`` as a keyword argument or in a dict.
    """

    amount: float
    currency: str
    scope: Optional[str] = None  # webinar | series
    billing: Optional[str] = None  # once | per_session
    gateway: Optional[str] = None  # stripe | razorpay | paypal
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RegistrationSettings(_Part):
    """Registration settings for ``schedule_webinar(registration=...)``.

    Same shape as ``update_registration`` without price, reminders and banner,
    which are set with ``update_registration`` after the webinar exists.
    """

    mode: Optional[str] = None  # none | page | external
    open: Optional[bool] = None  # legacy switch; prefer mode
    external_url: Optional[str] = None
    capacity: Optional[int] = None
    closes_at: Optional[str] = None
    fields: Optional[RegistrationFields] = None
    questions: Optional[List[RegistrationQuestion]] = None
    highlights: Optional[List[str]] = None
    show_speakers: Optional[bool] = None
    show_host: Optional[bool] = None
    show_seats_left: Optional[bool] = None
    landing: Optional[LandingPage] = None
    extra: Dict[str, Any] = field(default_factory=dict)


__all__ = [
    "AgendaItem",
    "FaqItem",
    "LandingHost",
    "LandingPage",
    "RegistrationFields",
    "RegistrationQuestion",
    "RegistrationSettings",
    "Speaker",
    "WebinarPrice",
    "to_plain",
    "REGISTRATION_MODES",
    "FIELD_STATES",
    "QUESTION_TYPES",
    "MEDIA_KINDS",
    "REMINDER_OFFSETS",
    "PARTICIPANT_ROLES",
]
