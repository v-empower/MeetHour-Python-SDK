"""Webinar registration, registrants, payments and participants."""

import io
import json
from email import policy
from email.parser import BytesParser

import pytest
import responses

from pymeethour import MeetHourApiError, MeetHourClient, MeetHourValidationError
from pymeethour.models import ScheduleWebinarRequest, UpdateRegistrationRequest
from pymeethour.webinar import (
    AgendaItem,
    FaqItem,
    LandingPage,
    RegistrationFields,
    RegistrationQuestion,
    RegistrationSettings,
    Speaker,
    WebinarPrice,
)

API = "https://api.meethour.io/api/v1.2/"

# method, path, request fields
NEW_ENDPOINTS = [
    ("view_registration", "webinar/registration/view", {"room": "MHR1"}),
    ("update_registration", "webinar/registration/update", {"room": "MHR1", "mode": "page", "capacity": 50}),
    ("view_registrant", "webinar/registrants/view", {"room": "MHR1", "registrant_id": 7}),
    ("delete_registrants", "webinar/registrants/delete", {"meeting_id": "M1", "registrant_ids": [1, 2]}),
    ("resend_registrant_email", "webinar/registrants/resend", {"room": "MHR1", "email": "a@example.com"}),
    ("import_registrants", "webinar/registrants/import",
     {"room": "MHR1", "registrants": [{"email": "a@example.com", "first_name": "A"}], "contact_group_id": 3}),
    ("list_webinar_payments", "webinar/payments/list", {"room": "MHR1"}),
    ("list_participants", "webinar/participants/list", {"room": "MHR1"}),
    ("add_participant", "webinar/participants/add",
     {"room": "MHR1", "name": "Pat", "role": "panelist", "email": "p@example.com", "notify": False}),
    ("update_participant", "webinar/participants/update", {"room": "MHR1", "participant_id": 4, "role": "presenter"}),
    ("remove_participant", "webinar/participants/remove", {"room": "MHR1", "email": "p@example.com", "notify": True}),
]


def body(call):
    return json.loads(call.request.body)


def multipart(call):
    """Decode a multipart request into ({field: value}, {field: (filename, content_type, bytes)})."""
    raw = call.request.body
    raw = raw if isinstance(raw, bytes) else raw.encode()
    message = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + call.request.headers["Content-Type"].encode() + b"\r\n\r\n" + raw
    )
    fields, files = {}, {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if part.get_filename() is not None:
            files[name] = (part.get_filename(), part.get_content_type(), part.get_payload(decode=True))
        else:
            fields[name] = part.get_payload(decode=True).decode()
    return fields, files


@pytest.fixture
def client():
    return MeetHourClient("tok")


@pytest.mark.parametrize("method,path,fields", NEW_ENDPOINTS)
@responses.activate
def test_new_endpoint_url_and_json_body(client, method, path, fields):
    responses.add(responses.POST, API + path, json={"success": True})
    getattr(client.webinars, method)(**fields)
    call = responses.calls[0]
    assert call.request.url == API + path
    assert call.request.headers["Content-Type"] == "application/json"
    assert call.request.headers["Authorization"] == "Bearer tok"
    assert body(call) == fields


@responses.activate
def test_export_registrants_returns_csv_text(client):
    csv = "email,first_name\r\nzoë@example.com,Zoë\r\n"
    responses.add(responses.POST, API + "webinar/registrants/export",
                  body=csv.encode("utf-8"), content_type="text/csv")
    result = client.webinars.export_registrants(room="MHR1")
    assert result == csv
    assert body(responses.calls[0]) == {"room": "MHR1"}


@responses.activate
def test_export_registrants_errors_still_raise(client):
    responses.add(responses.POST, API + "webinar/registrants/export", status=404,
                  json={"success": False, "message": "Webinar not found"})
    with pytest.raises(MeetHourApiError) as err:
        client.export_registrants(room="nope")
    assert (err.value.status, err.value.message) == (404, "Webinar not found")
    responses.replace(responses.POST, API + "webinar/registrants/export",
                      json={"success": False, "message": "Registration is off"})
    with pytest.raises(MeetHourApiError):
        client.export_registrants(room="MHR1")


@responses.activate
def test_upload_media_sends_multipart_with_a_file(client, tmp_path):
    responses.add(responses.POST, API + "webinar/registration/media",
                  json={"success": True, "url": "https://cdn.example.test/p.png", "kind": "photo"})
    image = tmp_path / "speaker.png"
    image.write_bytes(b"\x89PNG-data")
    result = client.webinars.upload_registration_media(room="MHR1", kind="photo", file=str(image))
    assert result["kind"] == "photo"
    call = responses.calls[0]
    assert call.request.headers["Content-Type"].startswith("multipart/form-data; boundary=")
    assert call.request.headers["Authorization"] == "Bearer tok"
    fields, files = multipart(call)
    assert fields == {"room": "MHR1", "kind": "photo"}
    assert files == {"file": ("speaker.png", "image/png", b"\x89PNG-data")}


@pytest.mark.parametrize("value,expected", [
    (b"raw-bytes", ("upload", "application/octet-stream", b"raw-bytes")),
    (("clip.mp4", b"video-bytes"), ("clip.mp4", "video/mp4", b"video-bytes")),
    (("a.bin", b"x", "application/x-custom"), ("a.bin", "application/x-custom", b"x")),
])
@responses.activate
def test_upload_accepts_bytes_and_tuples(client, value, expected):
    responses.add(responses.POST, API + "webinar/registration/media", json={"success": True})
    client.upload_registration_media(room="MHR1", kind="video", file=value)
    assert multipart(responses.calls[0])[1]["file"] == expected


@responses.activate
def test_upload_accepts_an_open_stream(client):
    responses.add(responses.POST, API + "webinar/registration/media", json={"success": True})
    stream = io.BytesIO(b"stream-bytes")
    stream.name = "/tmp/banner.jpg"
    client.upload_registration_media(room="MHR1", kind="image", file=stream)
    assert multipart(responses.calls[0])[1]["file"] == ("banner.jpg", "image/jpeg", b"stream-bytes")


@responses.activate
def test_update_registration_with_banner_encodes_nested_fields_in_brackets(client):
    responses.add(responses.POST, API + "webinar/registration/update", json={"success": True})
    client.webinars.update_registration(
        room="MHR1",
        mode="page",
        show_host=True,
        show_seats_left=False,
        fields=RegistrationFields(phone="required", org="optional"),
        questions=[RegistrationQuestion("Team size", type="select", options=["1-10", "11+"], required=True)],
        price=WebinarPrice(amount=19.99, currency="usd"),
        reminders=[1440, 60],
        landing=LandingPage(tagline="Hi", faq=[FaqItem(q="Q?", a="A.")]),
        banner=("banner.png", b"png-bytes"),
    )
    fields, files = multipart(responses.calls[0])
    assert files == {"banner": ("banner.png", "image/png", b"png-bytes")}
    assert fields == {
        "room": "MHR1",
        "mode": "page",
        "show_host": "1",
        "show_seats_left": "0",
        "fields[phone]": "required",
        "fields[org]": "optional",
        "questions[0][label]": "Team size",
        "questions[0][type]": "select",
        "questions[0][required]": "1",
        "questions[0][options][0]": "1-10",
        "questions[0][options][1]": "11+",
        "price[amount]": "19.99",
        "price[currency]": "usd",
        "reminders[0]": "1440",
        "reminders[1]": "60",
        "landing[tagline]": "Hi",
        "landing[faq][0][q]": "Q?",
        "landing[faq][0][a]": "A.",
    }


@responses.activate
def test_update_registration_without_a_file_is_json_with_typed_models(client):
    responses.add(responses.POST, API + "webinar/registration/update", json={"success": True})
    client.update_registration(UpdateRegistrationRequest(
        room="MHR1",
        landing=LandingPage(agenda=[AgendaItem(time="10:00", title="Intro")],
                            speakers=[Speaker(name="Sam", company="Acme")], show_faq=False),
        price=WebinarPrice(amount=5, currency="eur", billing="per_session"),
        remove_banner=True,
    ))
    call = responses.calls[0]
    assert call.request.headers["Content-Type"] == "application/json"
    assert body(call) == {
        "room": "MHR1",
        "landing": {"agenda": [{"time": "10:00", "title": "Intro"}],
                    "speakers": [{"name": "Sam", "company": "Acme"}], "show_faq": False},
        "price": {"amount": 5, "currency": "eur", "billing": "per_session"},
        "remove_banner": True,
    }


@responses.activate
def test_price_none_removes_the_price(client):
    responses.add(responses.POST, API + "webinar/registration/update", json={"success": True})
    client.update_registration(room="MHR1", price=None)
    assert body(responses.calls[0]) == {"room": "MHR1", "price": None}


@responses.activate
def test_schedule_webinar_with_registration_and_notify(client):
    responses.add(responses.POST, API + "webinar/schedule", json={"success": True, "registration": {"mode": "page"}})
    result = client.webinars.schedule_webinar(ScheduleWebinarRequest(
        startAt="2026-12-30T15:00:00Z", endAt="2026-12-30T16:00:00Z", title="Launch", notify=True,
        registration=RegistrationSettings(mode="page", capacity=100,
                                          questions=[RegistrationQuestion("Role")]),
    ))
    assert result["registration"] == {"mode": "page"}
    assert body(responses.calls[0]) == {
        "startAt": "2026-12-30T15:00:00Z", "endAt": "2026-12-30T16:00:00Z", "title": "Launch", "notify": True,
        "registration": {"mode": "page", "capacity": 100, "questions": [{"label": "Role", "type": "text"}]},
    }


def test_required_fields_on_new_endpoints(client):
    with responses.RequestsMock() as mock:
        with pytest.raises(MeetHourValidationError) as err:
            client.upload_registration_media(room="MHR1")
        assert err.value.missing == ["kind", "file"]
        with pytest.raises(MeetHourValidationError) as err:
            client.add_participant(room="MHR1", name="Pat")
        assert err.value.missing == ["role"]
        assert len(mock.calls) == 0


def test_bad_file_value(client):
    with pytest.raises(TypeError):
        client.upload_registration_media(room="MHR1", kind="photo", file=12345)


@responses.activate
def test_upload_is_resent_after_token_refresh():
    client = MeetHourClient("old", client_id="c", client_secret="s", refresh_token="R")
    url = API + "webinar/registration/media"
    responses.add(responses.POST, url, status=401, json={"message": "Unauthenticated."})
    responses.add(responses.POST, "https://api.meethour.io/oauth/token", json={"access_token": "new"})
    responses.add(responses.POST, url, json={"success": True})
    client.upload_registration_media(room="MHR1", kind="photo", file=io.BytesIO(b"same-bytes"))
    first, retry = responses.calls[0], responses.calls[2]
    assert retry.request.headers["Authorization"] == "Bearer new"
    assert multipart(first)[1]["file"][2] == multipart(retry)[1]["file"][2] == b"same-bytes"


def test_pending_endpoints_are_documented():
    from pymeethour import ENDPOINTS_BY_NAME

    for name, py in [("listParticipants", "list_participants"), ("addParticipant", "add_participant"),
                     ("updateParticipant", "update_participant"), ("removeParticipant", "remove_participant")]:
        assert ENDPOINTS_BY_NAME[name].pending == "portal PR #1581"
        assert "portal PR #1581" in getattr(MeetHourClient, py).__doc__
