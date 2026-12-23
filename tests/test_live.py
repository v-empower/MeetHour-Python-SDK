"""Opt-in smoke test against a real Meet Hour account.

Runs only when these are set (in the environment or an uncommitted .env file):
MEETHOUR_CLIENT_ID, MEETHOUR_CLIENT_SECRET, MEETHOUR_USERNAME, MEETHOUR_PASSWORD,
and optionally MEETHOUR_BASE_URL. Only read-only endpoints are called.
"""

import os

import pytest

from pymeethour import MeetHourClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ("MEETHOUR_CLIENT_ID", "MEETHOUR_CLIENT_SECRET", "MEETHOUR_USERNAME", "MEETHOUR_PASSWORD")


def _load_dotenv():
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()
pytestmark = pytest.mark.skipif(
    not all(os.environ.get(k) for k in REQUIRED),
    reason="live smoke test: set " + ", ".join(REQUIRED),
)


def test_live_login_and_read_only_calls():
    client = MeetHourClient(
        base_url=os.environ.get("MEETHOUR_BASE_URL") or "https://api.meethour.io",
        client_id=os.environ["MEETHOUR_CLIENT_ID"],
        client_secret=os.environ["MEETHOUR_CLIENT_SECRET"],
    )
    token = client.login(username=os.environ["MEETHOUR_USERNAME"], password=os.environ["MEETHOUR_PASSWORD"])
    assert token.get("access_token") and client.access_token
    assert client.utility.get_timezones()
    assert client.account.get_user_details_from_token()
    assert client.meetings.upcoming_meetings(limit=1, page=1) is not None
