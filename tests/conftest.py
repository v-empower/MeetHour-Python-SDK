import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

BASE = "https://api.meethour.io"


@pytest.fixture(scope="session")
def spec():
    with open(os.path.join(ROOT, "spec", "endpoints.json")) as fh:
        return json.load(fh)


@pytest.fixture
def client():
    from pymeethour import MeetHourClient

    return MeetHourClient("tok")
