import json

import pytest
import requests
import responses

from pymeethour import (
    MeetHourApiError,
    MeetHourClient,
    MeetHourNetworkError,
    MeetHourValidationError,
)
from pymeethour.models import AddContactRequest, ScheduleMeetingRequest

BASE = "https://api.meethour.io"

MEETING = dict(
    meeting_name="Sync", passcode="123456", meeting_date="25-12-2026", meeting_time="10:00",
    meeting_meridiem="AM", duration_hr=1, duration_min=0, timezone="UTC",
)


def body(call):
    return json.loads(call.request.body) if call.request.body else {}


def dummy_request(ep):
    return {f: (b"x" if f in ep.get("multipart", []) else "x") for f in ep["required"]}


@responses.activate
def test_every_endpoint_hits_its_url_with_its_method(spec):
    client = MeetHourClient("tok", client_id="cid", client_secret="sec", refresh_token="r")
    for ep in spec["endpoints"]:
        url = "{}/api/v1.2/{}".format(BASE, ep["path"]) if ep["versioned"] else "{}/{}".format(BASE, ep["path"])
        responses.reset()
        responses.add(ep["http"], url, json={"success": True, "name": ep["name"], "access_token": "tok"})
        module = getattr(client, ep["module"])
        py = __import__("re").sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", ep["name"]).lower()
        result = getattr(module, py)(dummy_request(ep))
        if ep.get("response") == "text":
            assert isinstance(result, str) and '"name": "{}"'.format(ep["name"]) in result
        else:
            assert result["name"] == ep["name"]
        call = responses.calls[0]
        assert call.request.method == ep["http"]
        if ep["auth"]:
            assert call.request.headers["Authorization"] == "Bearer tok", ep["name"]
        else:
            assert "Authorization" not in call.request.headers, ep["name"]


@responses.activate
def test_headers_and_json_body(client):
    responses.add(responses.POST, BASE + "/api/v1.2/customer/addcontact", json={"success": True})
    client.contacts.add_contact(email="a@example.com", firstname="A")
    req = responses.calls[0].request
    assert req.headers["Accept"] == "application/json"
    assert req.headers["Content-Type"] == "application/json"
    assert req.headers["User-Agent"].startswith("meethour-python-sdk/1.1.0")
    assert body(responses.calls[0]) == {"email": "a@example.com", "firstname": "A"}


@responses.activate
def test_custom_base_url_and_api_version():
    client = MeetHourClient("t", base_url="https://staging.example.test/", api_version="v1.9")
    responses.add(responses.POST, "https://staging.example.test/api/v1.9/meeting/viewmeeting", json={})
    responses.add(responses.POST, "https://staging.example.test/oauth/token", json={"access_token": "n"})
    responses.add(responses.POST, "https://staging.example.test/api/v1.3/customer/meeting_analytics", json={})
    client.view_meeting(meeting_id="M1")
    client.login(client_id="c", client_secret="s", username="u", password="p")
    client.meeting_analytics_v13(meeting_id="M1")
    assert [c.request.url for c in responses.calls] == [
        "https://staging.example.test/api/v1.9/meeting/viewmeeting",
        "https://staging.example.test/oauth/token",
        "https://staging.example.test/api/v1.3/customer/meeting_analytics",
    ]


def test_clients_do_not_share_state():
    a = MeetHourClient("a", base_url="https://one.test")
    b = MeetHourClient("b")
    assert a.base_url != b.base_url and a.access_token != b.access_token
    assert a.meetings._client is a and b.meetings._client is b


@responses.activate
def test_get_endpoint_sends_no_body(client):
    responses.add(responses.GET, BASE + "/api/v1.2/userdetails", json={"success": True})
    client.account.get_user_details_from_token()
    assert responses.calls[0].request.method == "GET"
    assert not responses.calls[0].request.body


def test_missing_required_fields_raise_before_sending(client):
    with responses.RequestsMock() as mock:  # any request would fail the test
        with pytest.raises(MeetHourValidationError) as err:
            client.meetings.schedule_meeting(meeting_name="Sync")
        assert "passcode" in err.value.missing and "meeting_name" not in err.value.missing
        assert isinstance(err.value, ValueError)
        assert len(mock.calls) == 0


@responses.activate
def test_archive_meeting_with_only_meeting_id_is_sent(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/archivemeeting", json={"success": True})
    client.meetings.archive_meeting(meeting_id="MH123")
    assert len(responses.calls) == 1
    assert body(responses.calls[0]) == {"meeting_id": "MH123"}


@responses.activate
def test_extra_keys_pass_through_and_kwargs_win(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/schedulemeeting", json={"success": True})
    client.schedule_meeting(dict(MEETING, brand_new_field=1), meeting_name="Override")
    sent = body(responses.calls[0])
    assert sent["brand_new_field"] == 1 and sent["meeting_name"] == "Override"


@responses.activate
def test_weekly_week_days_is_sent_as_a_list(client):
    from pymeethour.type.ScheduleMeetingType import ScheduleMeeting

    responses.add(responses.POST, BASE + "/api/v1.2/meeting/schedulemeeting", json={"success": True})
    client.schedule_meeting(MEETING, weeklyWeekDays=3)
    client.schedule_meeting(MEETING, weeklyWeekDays=[1, 3])
    legacy = ScheduleMeeting("Sync", "123456", "10:00", "AM", "25-12-2026", "UTC",
                             duration_hr=1, duration_min=0, weeklyWeekDays=[2, 4])
    client.schedule_meeting(legacy)
    legacy_int = ScheduleMeeting("Sync", "123456", "10:00", "AM", "25-12-2026", "UTC",
                                 duration_hr=1, duration_min=0, weeklyWeekDays=5)
    client.schedule_meeting(legacy_int)
    assert [body(c)["weeklyWeekDays"] for c in responses.calls] == [[3], [1, 3], [2, 4], [5]]


@responses.activate
def test_dataclass_request(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/schedulemeeting", json={"success": True})
    responses.add(responses.POST, BASE + "/api/v1.2/customer/addcontact", json={"success": True})
    client.schedule_meeting(ScheduleMeetingRequest(**MEETING, agenda=None, extra={"x": 1}))
    client.add_contact(AddContactRequest(email="a@example.com", firstname="A", lastname="B"))
    assert body(responses.calls[0]) == dict(MEETING, x=1)
    assert body(responses.calls[1]) == {"email": "a@example.com", "firstname": "A", "lastname": "B"}


@responses.activate
def test_legacy_type_object_as_request(client):
    from pymeethour.type.ViewMeetings import ViewMeeting

    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting", json={"success": True})
    client.meetings.view_meeting(ViewMeeting("M1"))
    assert body(responses.calls[0]) == {"meeting_id": "M1"}


def test_bad_request_type(client):
    with pytest.raises(TypeError):
        client.view_meeting(42)


def test_unknown_endpoint_name(client):
    with pytest.raises(ValueError):
        client.call("noSuchEndpoint")


@responses.activate
def test_http_error_raises_api_error(client):
    responses.add(
        responses.POST, BASE + "/api/v1.2/customer/addcontact", status=422,
        json={"success": False, "code": 422, "message": "The email field is required.",
              "errors": {"email": ["The email field is required."]}},
    )
    with pytest.raises(MeetHourApiError) as err:
        client.add_contact(email="", firstname="A")
    e = err.value
    assert (e.status, e.code, e.message) == (422, 422, "The email field is required.")
    assert e.errors == {"email": ["The email field is required."]}
    assert e.body["success"] is False


@responses.activate
def test_success_false_with_http_200_raises(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting",
                  json={"success": False, "code": 404, "message": "Meeting not found"})
    with pytest.raises(MeetHourApiError) as err:
        client.view_meeting(meeting_id="nope")
    assert (err.value.status, err.value.code, err.value.message) == (200, 404, "Meeting not found")


@responses.activate
def test_oauth_error_message(client):
    responses.add(responses.POST, BASE + "/oauth/token", status=401,
                  json={"error": "invalid_client", "error_description": "Client authentication failed",
                        "message": "Client authentication failed"})
    with pytest.raises(MeetHourApiError) as err:
        client.login(client_id="c", client_secret="s", username="u", password="p")
    assert err.value.status == 401 and err.value.message == "Client authentication failed"


@responses.activate
def test_non_json_error_body(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting", status=502, body="Bad Gateway")
    with pytest.raises(MeetHourApiError) as err:
        client.view_meeting(meeting_id="M1")
    assert err.value.status == 502 and err.value.body == "Bad Gateway"


@responses.activate
def test_non_json_success_body_raises(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting", body="<html>")
    with pytest.raises(MeetHourApiError):
        client.view_meeting(meeting_id="M1")


@responses.activate
def test_network_error_is_raised_not_returned(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting",
                  body=requests.exceptions.ConnectionError("boom"))
    with pytest.raises(MeetHourNetworkError) as err:
        client.view_meeting(meeting_id="M1")
    assert isinstance(err.value.cause, requests.exceptions.ConnectionError)
    assert err.value.__cause__ is err.value.cause


def test_timeout_is_passed_to_session():
    seen = {}

    class Session:
        def request(self, method, url, **kwargs):
            seen.update(kwargs, method=method, url=url)
            r = requests.Response()
            r.status_code, r._content = 200, b'{"success": true}'
            return r

    MeetHourClient("t", timeout=7, session=Session()).view_meeting(meeting_id="M1")
    assert seen["timeout"] == 7 and seen["method"] == "POST"


@responses.activate
def test_login_stores_tokens_and_fills_client_credentials():
    client = MeetHourClient(client_id="cid", client_secret="sec")
    responses.add(responses.POST, BASE + "/oauth/token",
                  json={"access_token": "A1", "refresh_token": "R1", "token_type": "Bearer"})
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting", json={"success": True})
    client.login(username="u@example.com", password="pw")
    assert body(responses.calls[0]) == {
        "client_id": "cid", "client_secret": "sec", "username": "u@example.com",
        "password": "pw", "grant_type": "password"}
    assert client.access_token == "A1" and client.stored_refresh_token == "R1"
    client.view_meeting(meeting_id="M1")
    assert responses.calls[1].request.headers["Authorization"] == "Bearer A1"


@responses.activate
def test_refresh_token_uses_stored_values():
    client = MeetHourClient(client_id="cid", client_secret="sec", refresh_token="R0")
    responses.add(responses.POST, BASE + "/oauth/token", json={"access_token": "A2", "refresh_token": "R2"})
    client.auth.refresh_token()
    assert body(responses.calls[0]) == {
        "client_id": "cid", "client_secret": "sec", "refresh_token": "R0", "grant_type": "refresh_token"}
    assert (client.access_token, client.stored_refresh_token) == ("A2", "R2")


@responses.activate
def test_forgot_password_url_and_credentials():
    client = MeetHourClient(client_id="cid", client_secret="sec")
    responses.add(responses.POST, BASE + "/api/v1.2/forgotpassword", json={"success": True})
    client.forgot_password(email="u@example.com")
    assert responses.calls[0].request.url == BASE + "/api/v1.2/forgotpassword"
    assert body(responses.calls[0]) == {"client_id": "cid", "client_secret": "sec", "email": "u@example.com"}


@responses.activate
def test_auto_refresh_on_401_then_retry_once():
    client = MeetHourClient("old", client_id="cid", client_secret="sec", refresh_token="R0")
    url = BASE + "/api/v1.2/meeting/viewmeeting"
    responses.add(responses.POST, url, status=401, json={"message": "Unauthenticated."})
    responses.add(responses.POST, BASE + "/oauth/token", json={"access_token": "new", "refresh_token": "R1"})
    responses.add(responses.POST, url, json={"success": True, "meeting": "M1"})
    assert client.view_meeting(meeting_id="M1")["meeting"] == "M1"
    assert [c.request.url for c in responses.calls] == [url, BASE + "/oauth/token", url]
    assert responses.calls[0].request.headers["Authorization"] == "Bearer old"
    assert responses.calls[2].request.headers["Authorization"] == "Bearer new"
    assert client.stored_refresh_token == "R1"


@responses.activate
def test_auto_refresh_happens_only_once():
    client = MeetHourClient("old", client_id="cid", client_secret="sec", refresh_token="R0")
    url = BASE + "/api/v1.2/meeting/viewmeeting"
    responses.add(responses.POST, url, status=401, json={"message": "Unauthenticated."})
    responses.add(responses.POST, BASE + "/oauth/token", json={"access_token": "new"})
    responses.add(responses.POST, url, status=401, json={"message": "Unauthenticated."})
    with pytest.raises(MeetHourApiError) as err:
        client.view_meeting(meeting_id="M1")
    assert err.value.status == 401 and len(responses.calls) == 3


@responses.activate
def test_no_auto_refresh_without_credentials_or_when_disabled():
    url = BASE + "/api/v1.2/meeting/viewmeeting"
    responses.add(responses.POST, url, status=401, json={"message": "Unauthenticated."})
    for client in (MeetHourClient("t", refresh_token="R0"),
                   MeetHourClient("t", client_id="c", client_secret="s", refresh_token="R", auto_refresh=False)):
        responses.calls.reset()
        with pytest.raises(MeetHourApiError):
            client.view_meeting(meeting_id="M1")
        assert len(responses.calls) == 1


SHARE_FIELDS = ("presentation_mode", "share_audio", "share_video")


@responses.activate
def test_presentation_and_share_options_sent_only_when_set(client):
    from pymeethour.models import EditMeetingRequest, EditPersonalMeetingRequest, ScheduleMeetingRequest
    from pymeethour.type.EditMeetingType import EditMeeting
    from pymeethour.type.ScheduleMeetingType import ScheduleMeeting

    for path in ("meeting/schedulemeeting", "meeting/editmeeting", "meeting/editpersonal_meeting"):
        responses.add(responses.POST, "{}/api/v1.2/{}".format(BASE, path), json={"success": True})
    edit = dict(MEETING, meeting_id="M1")
    personal = dict(id=1, meeting_id="M1", meeting_name="Room", meeting_description="d", meeting_password="1")
    legacy_args = ("Sync", "123456", "10:00", "AM", "25-12-2026", "UTC")

    # Not set: left out (schedule turns them on, edit keeps the saved value).
    client.schedule_meeting(ScheduleMeetingRequest(**MEETING))
    client.edit_meeting(EditMeetingRequest(**edit))
    client.edit_personal_meeting(EditPersonalMeetingRequest(**personal))
    client.schedule_meeting(ScheduleMeeting(*legacy_args, duration_hr=1, duration_min=0))
    client.edit_meeting(EditMeeting("M1", duration_hr=1, duration_min=0, meeting_date="25-12-2026",
                                    meeting_time="10:00", meeting_meridiem="AM", timezone="UTC"))
    for call in responses.calls:
        assert not set(SHARE_FIELDS) & set(body(call)), call.request.url

    # Set (0 included): sent as given.
    responses.calls.reset()
    off = dict(presentation_mode=0, share_audio=1, share_video=0)
    client.schedule_meeting(ScheduleMeetingRequest(**MEETING, **off))
    client.meetings.edit_meeting(edit, **off)
    client.edit_personal_meeting(EditPersonalMeetingRequest(**personal, **off))
    client.schedule_meeting(ScheduleMeeting(*legacy_args, duration_hr=1, duration_min=0, **off))
    client.edit_meeting(EditMeeting("M1", duration_hr=1, duration_min=0, meeting_date="25-12-2026",
                                    meeting_time="10:00", meeting_meridiem="AM", timezone="UTC", **off))
    for call in responses.calls:
        assert {k: body(call)[k] for k in SHARE_FIELDS} == off, call.request.url


@responses.activate
def test_share_options_via_meeting_settings_and_options(client):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/schedulemeeting", json={"success": True})
    client.schedule_meeting(MEETING, meeting_settings={"PRESENTATION_MODE": 0, "SHARE_AUDIO": 1, "SHARE_VIDEO": 0},
                            options=["PRESENTATION_MODE", "SHARE_AUDIO"])
    sent = body(responses.calls[0])
    assert sent["meeting_settings"] == {"PRESENTATION_MODE": 0, "SHARE_AUDIO": 1, "SHARE_VIDEO": 0}
    assert sent["options"] == ["PRESENTATION_MODE", "SHARE_AUDIO"]
    assert not set(SHARE_FIELDS) & set(sent)


@responses.activate
def test_timezones_and_countries_send_the_bearer_token(client):
    responses.add(responses.POST, BASE + "/api/v1.2/getTimezone", json={"success": True})
    responses.add(responses.POST, BASE + "/api/v1.2/getCountrylist", json={"success": True})
    client.utility.get_timezones()
    client.utility.get_countries()
    assert [c.request.headers.get("Authorization") for c in responses.calls] == ["Bearer tok"] * 2


@pytest.mark.parametrize("status,payload,message", [
    (200, {"error": "invalid_grant", "error_description": "The user credentials were incorrect.",
           "message": "The user credentials were incorrect."}, "The user credentials were incorrect."),
    (200, {"error": "invalid_request"}, "invalid_request"),
    (200, {"success": True}, "No access_token in the response"),
    (400, {"error": "invalid_grant", "error_description": "Bad refresh token"}, "Bad refresh token"),
])
@responses.activate
def test_token_responses_without_access_token_raise(status, payload, message):
    client = MeetHourClient(client_id="cid", client_secret="sec", refresh_token="R0")
    responses.add(responses.POST, BASE + "/oauth/token", status=status, json=payload)
    for call in (lambda: client.login(username="u", password="wrong"), client.refresh_token):
        with pytest.raises(MeetHourApiError) as err:
            call()
        assert (err.value.status, err.value.message, err.value.body) == (status, message, payload)
    assert client.access_token is None and client.stored_refresh_token == "R0"


@responses.activate
def test_group_contact_ids_are_sent_as_a_list(client):
    from pymeethour.models import AddContactsToGroupRequest, RemoveContactsFromGroupRequest

    responses.add(responses.POST, BASE + "/api/v1.2/customer/addmultiplecontactstogroup", json={"success": True})
    responses.add(responses.POST, BASE + "/api/v1.2/customer/removemultiplecontactsfromgroup", json={"success": True})
    client.contacts.add_contacts_to_group(group_id=9, contact_id=[1, 2])
    client.contacts.add_contacts_to_group(group_id=9, contact_id=3)
    client.add_contacts_to_group(AddContactsToGroupRequest(contact_id=4, group_id=9))
    client.remove_contacts_from_group(RemoveContactsFromGroupRequest(contact_id=[5, 6], group_id=9))
    client.contacts.remove_contacts_from_group(group_id=9, contact_id=7)
    assert [body(c)["contact_id"] for c in responses.calls] == [[1, 2], [3], [4], [5, 6], [7]]
    # The single-contact endpoint keeps a scalar id.
    responses.add(responses.POST, BASE + "/api/v1.2/customer/addcontacttogroup", json={"success": True})
    client.add_contact_to_group(group_id=9, contact_id=8)
    assert body(responses.calls[-1])["contact_id"] == 8
