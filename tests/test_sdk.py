"""Offline tests: the HTTP call is mocked, nothing reaches the Meet Hour API."""
import warnings
from unittest import mock

import pytest

from pymeethour.services import apiServices
from pymeethour.type import ArchiveMeeting, EditMeetingType, ScheduleMeetingType, ViewMeetings


def test_archive_sends_meeting_id():
    assert ArchiveMeeting.ArchiveMeetings("MH123").prepare() == {"meeting_id": "MH123"}
    assert ArchiveMeeting.ArchiveMeetings(meeting_id="MH123", send_calendar_invite=1).prepare() == {
        "meeting_id": "MH123",
        "send_calendar_invite": 1,
    }


def test_archive_old_id_keyword_still_works():
    body = ArchiveMeeting.ArchiveMeetings(id="MH123")
    assert body.prepare() == {"meeting_id": "MH123"}
    assert body.id == "MH123"


def test_archive_needs_meeting_id():
    with pytest.raises(TypeError):
        ArchiveMeeting.ArchiveMeetings()


def test_edit_meeting_sends_endBy():
    body = EditMeetingType.EditMeeting("MH123", endBy="NO_END").prepare()
    assert body["endBy"] == "NO_END"
    assert "end_by" not in body


def test_edit_meeting_old_end_by_keyword_is_sent_as_endBy():
    meeting = EditMeetingType.EditMeeting("MH123", end_by="END_TIMES")
    assert meeting.prepare()["endBy"] == "END_TIMES"
    meeting.end_by = "NO_END"
    assert meeting.prepare()["endBy"] == "NO_END"


def test_schedule_meeting_sends_meeting_agenda():
    body = ScheduleMeetingType.ScheduleMeeting(
        "Quick meeting", "123456", "10:00", "AM", "24-12-2026", "Asia/Kolkata", meeting_agenda="Plan"
    ).prepare()
    assert body["meeting_agenda"] == "Plan"


def _ok_response():
    response = mock.Mock(status_code=200, headers={"Content-Type": "application/json; charset=utf-8"}, text='{"success": true}')
    response.json.return_value = {"success": True}
    return response


def _service(**kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return apiServices.MHApiService(**kwargs)


def test_requests_use_default_timeout():
    service = _service()
    with mock.patch.object(service.http_client, "request", return_value=_ok_response()) as request:
        assert service.view_meetings("token", ViewMeetings.ViewMeeting("MH123")) == {"success": True}
    assert request.call_args.kwargs["timeout"] == apiServices.MHApiService.DEFAULT_TIMEOUT == 30
    assert request.call_args.kwargs["headers"]["Authorization"] == "Bearer token"
    assert request.call_args.args == ("POST", "https://api.meethour.io/api/v1.2/meeting/viewmeeting")


def test_custom_timeout():
    service = _service(timeout=(3, 10))
    with mock.patch.object(service.http_client, "request", return_value=_ok_response()) as request:
        service.archive_meetings("token", ArchiveMeeting.ArchiveMeetings("MH123"))
    assert request.call_args.kwargs["timeout"] == (3, 10)
    assert request.call_args.kwargs["json"] == {"meeting_id": "MH123"}


def test_edit_meeting_sends_endBy_through_the_service():
    service = _service()
    with mock.patch.object(service.http_client, "request", return_value=_ok_response()) as request:
        service.edit_meeting("token", EditMeetingType.EditMeeting("MH123", end_by="END_DATETIME"))
    body = request.call_args.kwargs["json"]
    assert body["endBy"] == "END_DATETIME" and "end_by" not in body
