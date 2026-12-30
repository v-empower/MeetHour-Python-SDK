class ArchiveMeetings:
    """Body for the archive meeting API: sends ``meeting_id`` (the meeting's Meet Hour ID, e.g. "MH1234...").

    ``ArchiveMeetings("MH1234")`` and ``ArchiveMeetings(meeting_id="MH1234")`` both work.
    The old keyword ``id=`` is still accepted and is sent as ``meeting_id``.
    """

    def __init__(self, meeting_id: str = None, send_calendar_invite: int = None, id: str = None):
        if meeting_id is None:
            meeting_id = id
        if meeting_id is None:
            raise TypeError("ArchiveMeetings() needs meeting_id")
        self.meeting_id = meeting_id
        self.send_calendar_invite = send_calendar_invite

    @property
    def id(self):
        """Kept for older code that read ``.id``; same value as ``meeting_id``."""
        return self.meeting_id

    def prepare(self):
        body = {"meeting_id": self.meeting_id}
        if self.send_calendar_invite is not None:
            body["send_calendar_invite"] = self.send_calendar_invite
        return body
