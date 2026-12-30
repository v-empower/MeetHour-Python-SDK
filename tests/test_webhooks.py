import hashlib
import hmac
import json

import pytest

from pymeethour import parse_event, verify_signature
from pymeethour.webhook import WebhookEvent, compute_signature
from pymeethour.webhook.webhooks import WebhookHandler

SECRET = "whsec_test"
BODY = json.dumps({"event_type": "join_meeting", "event_id": "evt_1",
                   "timestamp": "2026-12-22T10:00:00Z", "data": {"meeting_id": "MHR1"}})
SIG = hmac.new(SECRET.encode(), BODY.encode(), hashlib.sha256).hexdigest()


def test_valid_signature_str_and_bytes():
    assert verify_signature(BODY, SIG, SECRET)
    assert verify_signature(BODY.encode(), SIG.upper(), SECRET.encode())
    assert compute_signature(BODY, SECRET) == SIG


@pytest.mark.parametrize("body,sig,secret", [
    (BODY + " ", SIG, SECRET),
    (BODY, SIG[:-1] + ("0" if SIG[-1] != "0" else "1"), SECRET),
    (BODY, SIG, "other"),
    (BODY, None, SECRET),
    (BODY, "", SECRET),
    (BODY, SIG, ""),
])
def test_invalid_signatures(body, sig, secret):
    assert not verify_signature(body, sig, secret)


def test_parse_event():
    event = parse_event(BODY)
    assert isinstance(event, WebhookEvent)
    assert (event.event_type, event.event_id, event.timestamp) == ("join_meeting", "evt_1", "2026-12-22T10:00:00Z")
    assert event.data == {"meeting_id": "MHR1"} and event.is_known
    assert event.to_dict()["data"]["meeting_id"] == "MHR1"
    assert parse_event(BODY.encode()).event_id == "evt_1"
    assert not parse_event({"event_type": "other"}).is_known


@pytest.mark.parametrize("bad", ["not json", "[1, 2]"])
def test_parse_event_rejects_bad_bodies(bad):
    with pytest.raises(ValueError):
        parse_event(bad)


def test_old_webhook_handler_still_works():
    handler = WebhookHandler(SECRET)
    response, status = handler.handle_request(BODY, {"X-Signature": SIG})
    assert status == 200 and json.loads(response)["event_type"] == "join_meeting"
    _, status = handler.handle_request(BODY, {"X-Signature": "bad"})
    assert status == 400
