"""MHApiService and the pymeethour.type classes keep working."""

import json
import warnings

import pytest
import responses

import pymeethour.services.apiServices as apiServices
import pymeethour.type.ArchiveMeeting as ArchiveMeeting
import pymeethour.type.ContactsType as ContactsType
import pymeethour.type.LoginType as LoginType
import pymeethour.type.RefreshToken as RefreshToken
import pymeethour.type.ScheduleMeetingType as ScheduleMeetingType
from pymeethour import MeetHourApiError, MeetHourClient

BASE = "https://api.meethour.io"


@pytest.fixture
def service():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return apiServices.MHApiService()


def test_alias_is_a_client_and_warns():
    with pytest.warns(DeprecationWarning):
        s = apiServices.MHApiService()
    assert isinstance(s, MeetHourClient)
    assert s.BASE_URL == BASE and s.API_VERSION == "v1.2"


@responses.activate
def test_legacy_login(service):
    responses.add(responses.POST, BASE + "/oauth/token", json={"access_token": "A"})
    resp = service.login(LoginType.LoginType("cid", "sec", "password", "u@example.com", "pw"))
    assert resp["access_token"] == "A" and service.access_token == "A"
    assert json.loads(responses.calls[0].request.body)["grant_type"] == "password"


@responses.activate
def test_legacy_token_object_calls(service):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/schedulemeeting", json={"success": True})
    responses.add(responses.POST, BASE + "/api/v1.2/customer/contacts", json={"success": True})
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/archivemeeting", json={"success": True})
    meeting = ScheduleMeetingType.ScheduleMeeting("Sync", "123456", "10:00", "AM", "25-12-2026", "UTC")
    service.schedule_meeting("legacy-token", meeting)
    service.contacts("legacy-token", ContactsType.ContactsType(0, 10, 1))
    service.archive_meetings("legacy-token", ArchiveMeeting.ArchiveMeetings(5))
    for call in responses.calls:
        assert call.request.headers["Authorization"] == "Bearer legacy-token"
    # 1.0.x sent the prepared body without client-side required checks
    assert json.loads(responses.calls[0].request.body)["meeting_name"] == "Sync"
    assert json.loads(responses.calls[1].request.body) == {"exclude_hosts": 0, "limit": 10, "page": 1}


@responses.activate
def test_new_style_calls_work_on_alias(service):
    responses.add(responses.POST, BASE + "/api/v1.2/customer/addgroup", json={"success": True})
    service.access_token = "T"
    service.contacts_module.add_group(name="Team")
    service.add_group(name="Team")
    assert all(c.request.headers["Authorization"] == "Bearer T" for c in responses.calls)


@responses.activate
def test_legacy_refresh_token(service):
    responses.add(responses.POST, BASE + "/oauth/token", json={"access_token": "A2"})
    service.refresh_token("", RefreshToken.RefreshToken("cid", "sec", "R"))
    assert json.loads(responses.calls[0].request.body)["grant_type"] == "refresh_token"
    assert service.access_token == "A2"


def test_legacy_helpers(service):
    assert service.api_endpoint_url("login") == BASE + "/oauth/token"
    assert service.api_endpoint_url("recordings_list") == BASE + "/api/v1.2/customer/videorecordinglist"
    assert service.api_endpoint_url("nope") is None
    assert service.get_headers("t")["Authorization"] == "Bearer t"


@responses.activate
def test_legacy_errors_now_raise(service):
    responses.add(responses.POST, BASE + "/api/v1.2/meeting/viewmeeting", status=500, json={"message": "x"})
    with pytest.raises(MeetHourApiError):
        service.post_fetch("t", "view_meetings", {"meeting_id": 1})
