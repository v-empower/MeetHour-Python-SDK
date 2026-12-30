"""video_quality ("auto", "1080", "2160" or ""): optional, sent only when set."""

from pymeethour.type.EditMeetingType import EditMeeting
from pymeethour.type.ScheduleMeetingType import ScheduleMeeting


def schedule(**kwargs):
    return ScheduleMeeting("Sync", "123456", "10:00", "AM", "24-12-2026", "UTC", **kwargs).prepare()


def test_schedule_sends_video_quality_only_when_set():
    assert "video_quality" not in schedule()
    assert schedule(video_quality="1080")["video_quality"] == "1080"


def test_edit_sends_video_quality_only_when_set():
    assert "video_quality" not in EditMeeting("M1").prepare()
    # "" (the account's Config Settings) is a value, so it is sent.
    assert EditMeeting("M1", video_quality="").prepare()["video_quality"] == ""
    assert EditMeeting("M1", video_quality="2160").prepare()["video_quality"] == "2160"
