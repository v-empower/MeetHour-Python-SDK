"""Offline tests: the HTTP call is mocked, nothing reaches the Meet Hour API."""
from unittest import mock

import pytest

from pymeethour.services import apiServices
from pymeethour.type import ArchiveMeeting, EditMeetingType, ScheduleMeetingType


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
    response = mock.Mock()
    response.json.return_value = {"success": True}
    response.raise_for_status.return_value = None
    return response


def test_requests_use_default_timeout():
    service = apiServices.MHApiService()
    with mock.patch.object(service.http_client, "post", return_value=_ok_response()) as post:
        assert service.view_meetings("token", mock.Mock(prepare=lambda: {"meeting_id": "MH123"})) == {"success": True}
    assert post.call_args.kwargs["timeout"] == apiServices.MHApiService.DEFAULT_TIMEOUT
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer token"
    assert post.call_args.args[0] == "https://api.meethour.io/api/v1.2/meeting/viewmeeting"


def test_custom_timeout():
    service = apiServices.MHApiService(timeout=(3, 10))
    with mock.patch.object(service.http_client, "post", return_value=_ok_response()) as post:
        service.archive_meetings("token", ArchiveMeeting.ArchiveMeetings("MH123"))
    assert post.call_args.kwargs["timeout"] == (3, 10)
    assert post.call_args.kwargs["json"] == {"meeting_id": "MH123"}
