# MeetHour-Python-SDK

![MeetHour Logo](https://raw.githubusercontent.com/v-empower/MeetHour-Python-SDK/master/logo.png)

[Meet Hour - 100% free video conference solution](https://meethour.io)
Meet Hour is 100% free video conference solution with End to End Encrypted and many other features such as lobby mode, Donor box & Click&Pledge Connect for fundraising, Video call recording, Youtube Live Stream etc.

# Features:

    ✅  Free Unlimited Time Group Video Conference
    ✅  Upto 100 Participants Group Meeting
    ✅  Free Video Conference Recording
    ✅  YouTube Live Stream
    ✅  Raise funds via Click&Pledge Connect & DonorBox
    ✅  Virtual Background
    ✅  Live Pad
    ✅  Screensharing on Desktop & Mobile and many other features.

# Try out one free session -

    1. Website - https://meethour.io
    2. Android - https://bit.ly/2U239ll
    3. iOS - https://apple.co/3k8Rpbn

![ScreenShot](https://raw.githubusercontent.com/v-empower/MeetHour-Python-SDK/master/screenshot.png)

*The Core Python (Flask) example built on this SDK, connected to an account with sample data.*

# MeetHour API Documentation

API Documentation Link - https://docs.v-empower.com/docs/MeetHour-API/

### Pre-requisites
1. Go to meethour.io and sign up for the Developer or a higher plan. The API trial is 2 days without a card, or 5 days if you add a card.
2. Then go to the Developer menu and keep your credentials ready for this SDK.
3. Python 3.11 or later (see Installation).

## Meet Hour Python Example

Three runnable examples use this SDK for every public API (meetings, join, contacts, hosts, recordings,
transcriptions, analytics, webinars, subscription, notifications, webhooks and an API explorer), with the same UI:

- Core Python (Flask): https://github.com/v-empower/MeetHour-Web-MobileSDKs/tree/master/Web/Python/CorePython
- Django: https://github.com/v-empower/MeetHour-Web-MobileSDKs/tree/master/Web/Python/Django
- FastAPI: https://github.com/v-empower/MeetHour-Web-MobileSDKs/tree/master/Web/Python/FastAPI

## Installation

Requires Python 3.11 or newer (tested on 3.11, 3.12, 3.13, 3.14 and 3.15). 3.10 and older reached end of life and are not supported.

Version 1.1 (the `MeetHourClient` described below) is not on PyPI yet. Until it is published, install it from the
`master` branch:

```bash
pip install "pymeethour @ git+https://github.com/v-empower/MeetHour-Python-SDK@master"
# or with poetry
poetry add git+https://github.com/v-empower/MeetHour-Python-SDK.git#master
```

After the release:

```bash
pip install -U pymeethour        # or: poetry add pymeethour
```

### Quick start

```python
from pymeethour import MeetHourClient, MeetHourApiError

client = MeetHourClient(
    client_id="<CLIENT_ID>",          # Developer plan credentials from https://portal.meethour.io
    client_secret="<CLIENT_SECRET>",
)

# Stores the access token (and refresh token) on the client.
client.login(username="you@example.com", password="<PASSWORD>")

meeting = client.meetings.schedule_meeting(
    meeting_name="Weekly sync",
    passcode="123456",
    meeting_date="25-12-2026",
    meeting_time="10:00",
    meeting_meridiem="AM",
    duration_hr=1,
    duration_min=0,
    timezone="UTC",
)
meeting_id = meeting["data"]["meeting_id"]

details = client.meetings.view_meeting(meeting_id=meeting_id)
jwt = client.meetings.generate_jwt(meeting_id=meeting_id)["jwt"]

try:
    client.contacts.add_contact(email="guest@example.com", firstname="Guest")
except MeetHourApiError as err:
    print(err.status, err.code, err.message, err.errors)
```

Every endpoint is reachable two ways: grouped by module (`client.meetings.schedule_meeting(...)`) and flat on the client (`client.schedule_meeting(...)`). Each method takes a dict, a dataclass from `pymeethour.models`, keyword arguments, or a mix (keyword arguments win), and returns the decoded JSON response. Keys the SDK does not know are sent as-is, so new server fields work without an SDK release. Any endpoint can also be called by its catalogue name: `client.call("scheduleMeeting", {...})`.

### Client options

| Option | Default | Notes |
| --- | --- | --- |
| `access_token` | `None` | Bearer token; `login()` and `refresh_token()` set it. Read or set it as `client.access_token`. |
| `base_url` | `https://api.meethour.io` | API host. |
| `api_version` | `v1.2` | Used for versioned endpoints: `{base_url}/api/{api_version}/{path}`. Unversioned ones (`oauth/token`, `api/v1.3/...`) go to `{base_url}/{path}`. |
| `timeout` | `30` | Seconds. |
| `client_id`, `client_secret` | `None` | Filled into `login`, `refresh_token` and `forgot_password` when you leave them out; needed for auto-refresh. |
| `refresh_token` | `None` | Stored refresh token (`client.stored_refresh_token`); `login()` stores it for you. |
| `auto_refresh` | `True` | On HTTP 401, with a refresh token and client credentials, refresh once and retry once. |
| `session` | new `requests.Session` | Any object with `request(method, url, **kwargs)`; handy for proxies, retries and tests. |
| `user_agent` | `meethour-python-sdk/<version>` | |

All state is per instance, so several clients (different hosts, accounts or tokens) can run side by side.

### Errors

| Exception | When |
| --- | --- |
| `MeetHourValidationError` (a `ValueError`) | Required fields are missing; raised before anything is sent. `err.missing` lists them. |
| `MeetHourApiError` | HTTP status ≥ 400; HTTP 200 with `"success": false`; or a `login` / `refresh_token` response with no `access_token` (wrong credentials come back as HTTP 200 with `"error": "invalid_grant"`). Has `status`, `code`, `message`, `errors`, `body`. |
| `MeetHourNetworkError` | The request could not be made (DNS, connection, timeout, TLS). `err.cause` is the original exception. |

All three derive from `MeetHourError`.

### Request types

`pymeethour.models` has a dataclass per endpoint, named after it (`ScheduleMeetingRequest`, `CreateRegistrantRequest`, ...). Required fields are positional; optional ones default to `None` and are not sent; `extra={...}` adds keys the dataclass does not have yet.

```python
from pymeethour.models import ScheduleWebinarRequest

client.webinars.schedule_webinar(ScheduleWebinarRequest(
    startAt="2026-12-30T15:00:00Z", endAt="2026-12-30T16:00:00Z", title="Launch",
))
```

The 1.0.x classes in `pymeethour.type` still work wherever a request is accepted.

#### Presentation mode, share audio and share video

`schedule_meeting`, `edit_meeting` and `edit_personal_meeting` accept the optional fields `presentation_mode`, `share_audio` and `share_video` (`1` = on, `0` = off). They are sent only when set. Leave them out when scheduling and they are on; leave them out when editing and the saved value is kept. They can also be sent as `meeting_settings` keys (`PRESENTATION_MODE`, `SHARE_AUDIO`, `SHARE_VIDEO`) or as `options[]` entries; the first one sent decides. `view_meeting` / `personal_room` return them under `meeting.settings`, and `get_available_features` lists them.

```python
client.meetings.schedule_meeting(..., presentation_mode=1, share_audio=1, share_video=0)
client.meetings.edit_meeting(meeting_id="MHR123", ..., share_video=1)
```

They need the Meet Hour server release that adds them; an older server ignores them. The 1.0.x `ScheduleMeeting` and `EditMeeting` types accept them too.

### Full HD / Ultra HD video

`schedule_meeting` and `edit_meeting` (and the 1.0.x `ScheduleMeeting` and `EditMeeting` types) take an optional `video_quality`: `"1080"` (Full HD), `"2160"` (Ultra HD / 4K), `"auto"`, or `""` to use the account's Config Settings. Leave it out on edit to keep the saved value. Full HD / Ultra HD need the meeting owner's plan (Developer, Webinar, Enterprise or Enterprise Self Host) or exclusive access from Meet Hour; otherwise the API answers code `1151` (an unknown value answers `1152`).

```python
try:
    meeting = client.meetings.schedule_meeting(
        meeting_name="Product demo", passcode="123456",
        meeting_date="15-01-2027", meeting_time="10:00", meeting_meridiem="AM",
        duration_hr=1, duration_min=0, timezone="America/New_York",
        video_quality="1080",  # Full HD
    )
except MeetHourApiError as err:
    if err.code == 1151:
        print("This plan does not include Full HD / Ultra HD")
    raise

# Start a join token in Ultra HD: a starting quality and ceiling, not a lock
# (720, 480, 360 or 240 still lock the meeting to that quality).
jwt = client.meetings.generate_jwt(meeting_id=meeting_id, config={"customResolution": 2160})["jwt"]
```

In the meeting, Ultra HD is used only in one-to-one calls and Full HD for up to two videos at once; the quality steps down automatically on hot or slow devices, on cameras that cannot capture it and on slow connections. The mobile apps receive Full HD but never send it.

### Webinar registration, registrants and participants

Every webinar method takes `room` or `meeting_id`. Registration settings have typed helpers in `pymeethour.webinar`: `RegistrationSettings`, `RegistrationFields`, `RegistrationQuestion`, `LandingPage` (with `AgendaItem`, `Speaker`, `LandingHost`, `FaqItem`) and `WebinarPrice`. Plain dicts work too. Only the fields you set are sent, so updates are partial.

```python
from pymeethour.webinar import RegistrationQuestion, RegistrationSettings, WebinarPrice

webinar = client.webinars.schedule_webinar(
    startAt="2026-12-30T15:00:00Z", endAt="2026-12-30T16:00:00Z", title="Launch",
    registration=RegistrationSettings(mode="page", capacity=200,
                                      questions=[RegistrationQuestion("Company")]),
    notify=False,  # default: no invitations sent
)
room = webinar["room"]

client.webinars.update_registration(
    room=room,
    price=WebinarPrice(amount=19.99, currency="usd"),  # major units; price=None removes it
    reminders=[1440, 60],                              # minutes before the start
    banner="banner.png",                               # path, open file, bytes or (name, bytes)
)
photo = client.webinars.upload_registration_media(room=room, kind="photo", file="speaker.jpg")["url"]

client.webinars.import_registrants(room=room, registrants=[{"email": "a@example.com", "first_name": "Ana"}])
csv_text = client.webinars.export_registrants(room=room)   # a str, not JSON
payments = client.webinars.list_webinar_payments(room=room)["payments"]
```

**Uploads:** when a file field (`banner`, `file`) is set, the request is sent as `multipart/form-data`. The other fields go as form fields, nested ones in bracket notation (`questions[0][label]`), with booleans as `1`/`0`. Without a file the request is JSON. API errors raise `MeetHourApiError` either way, and also on the CSV export.

**Participants:** `list_participants`, `add_participant` (`name` and `role` required; role is `moderator`, `panelist`, `presenter`, `participant` or `visitor`), `update_participant` and `remove_participant`.

### Webhooks ([Documentation](https://docs.v-empower.com/docs/MeetHour-API/l1w139chzqcpp-meethour-webhooks))

Meet Hour signs every delivery with an HMAC-SHA256 hex digest of the raw body, keyed with your signing secret (https://portal.meethour.io/customer/webhooksettings), in the `X-Signature` header.

```python
from flask import Flask, request, abort
from pymeethour import verify_signature, parse_event

app = Flask(__name__)
SIGNING_SECRET = "<Signing secret>"

@app.post("/webhooks/meethour")
def meethour_webhook():
    raw = request.get_data()  # the raw bytes, before any JSON decoding
    if not verify_signature(raw, request.headers.get("X-Signature"), SIGNING_SECRET):
        abort(400)
    event = parse_event(raw)  # event_type, event_id, timestamp, data
    if event.event_type == "join_meeting":
        ...
    elif event.event_type == "exit_meeting":
        ...
    elif event.event_type == "save_meeting_recording":
        ...
    return {"ok": True}
```

`pymeethour.webhook.webhooks.WebhookHandler` from 1.0.x still works.

### Upgrading from 1.0.x

`MHApiService` is kept as a deprecated subclass of `MeetHourClient`. Its 1.0.x methods keep their signatures, so existing code runs unchanged:

```python
import pymeethour.services.apiServices as apiServices
from pymeethour.type import LoginType, ViewMeetings

apiservice = apiServices.MHApiService()
token = apiservice.login(LoginType.LoginType(CLIENT_ID, CLIENT_SECRET, "password", EMAIL, PASSWORD))["access_token"]
apiservice.view_meetings(token, ViewMeetings.ViewMeeting("MHR123"))
```

What changed:

- Errors raise `MeetHourApiError` / `MeetHourNetworkError` instead of being printed with `None` returned. Wrap calls in `try/except` where you relied on `None`.
- On `MHApiService`, `contacts` is still the 1.0.x method; the contacts module is `apiservice.contacts_module` (on `MeetHourClient` it is `client.contacts`).
- Forgot password now posts to `/api/v1.2/forgotpassword`.
- `ArchiveMeetings("MHR123")` sends `meeting_id` (the Meet Hour meeting ID); `ArchiveMeetings(id=...)` and `.id` still work.
- `EditMeeting(..., endBy=...)` sends `endBy`, the API's field (`END_DATETIME`, `END_TIMES` or `NO_END`); the old `end_by` keyword and attribute still work and are sent as `endBy`.
- `ScheduleMeeting` now sends `meeting_agenda` when it is set.

| 1.0.x `MHApiService` method | 1.1 `MeetHourClient` method |
| --- | --- |
| `login(login_object)` | `login(...)` / `auth.login(...)` |
| `refresh_token(token, obj)` | `refresh_token(...)` / `auth.refresh_token(...)` |
| `add_contact(token, obj)` | `contacts.add_contact(...)` |
| `contacts(token, obj)` | `contacts.list_contacts(...)` |
| `edit_contact(token, obj)` | `contacts.edit_contact(...)` |
| `schedule_meeting(token, obj)` | `meetings.schedule_meeting(...)` |
| `edit_meeting(token, obj)` | `meetings.edit_meeting(...)` |
| `view_meetings(token, obj)` | `meetings.view_meeting(...)` |
| `upcoming_meetings(token, obj)` | `meetings.upcoming_meetings(...)` |
| `completed_meetings(token, obj)` | `meetings.completed_meetings(...)` |
| `missed_meetings(token, obj)` | `meetings.missed_meetings(...)` |
| `archive_meetings(token, obj)` | `meetings.archive_meeting(...)` |
| `generate_jwt(token, obj)` | `meetings.generate_jwt(...)` |
| `recordings_list(token, obj)` | `recordings.list_recordings(...)` |
| `time_zone(token, obj)` | `utility.get_timezones()` |
| `user_details(token, obj)` | `account.get_user_details(...)` |

### Timeouts

Every API call waits at most 30 seconds by default. Change it with `MeetHourClient(timeout=60)` (or `apiServices.MHApiService(timeout=60)`), or pass a `(connect, read)` tuple, as in `requests`.

### API End Points Supported

All 114 public endpoints in the catalogue (`oauth/token` and one v1.3 analytics endpoint included). The list is kept in `spec/endpoints.json`; a test fails if any endpoint has no method. Versioned paths are relative to `https://api.meethour.io/api/v1.2/`; paths starting with `/` are relative to the host. 🔓 = no access token needed · 📎 = takes a file upload · 📄 = returns text (CSV). Full field reference: https://docs.v-empower.com/docs/MeetHour-API

<!-- methods:start -->
#### `client.auth`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `login` | POST | `/oauth/token` 🔓 | `client_id`, `client_secret`, `username`, `password` |
| `refresh_token` | POST | `/oauth/token` 🔓 | `client_id`, `client_secret`, `refresh_token` |
| `forgot_password` | POST | `forgotpassword` 🔓 | `client_id`, `client_secret`, `email` |

#### `client.meetings`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `generate_jwt` | POST | `getjwt` | `meeting_id` |
| `upcoming_meetings` | POST | `meeting/upcomingmeetings` | — |
| `completed_meetings` | POST | `meeting/completedmeetings` | — |
| `missed_meetings` | POST | `meeting/missedmeetings` | — |
| `personal_room` | POST | `meeting/personalroom` | — |
| `delete_meeting` | POST | `meeting/deletemeeting` | `meeting_id` |
| `remove_attendee` | POST | `meeting/removeAttendeeMeeting` | `id` |
| `schedule_meeting` | POST | `meeting/schedulemeeting` | `duration_hr`, `duration_min`, `meeting_date`, `meeting_meridiem`, `meeting_name`, `meeting_time`, `passcode`, `timezone` |
| `edit_meeting` | POST | `meeting/editmeeting` | `duration_hr`, `duration_min`, `meeting_date`, `meeting_id`, `meeting_meridiem`, `meeting_time`, `timezone` |
| `view_meeting` | POST | `meeting/viewmeeting` | `meeting_id` |
| `archive_meeting` | POST | `meeting/archivemeeting` | — |
| `archived_meetings` | POST | `meeting/archivmeetinglist` | — |
| `edit_personal_meeting` | POST | `meeting/editpersonal_meeting` | `id`, `meeting_description`, `meeting_id`, `meeting_name`, `meeting_password` |
| `cancel_meeting` | POST | `meeting/cancelmeeting` | `meeting_id` |
| `update_occurrence` | POST | `meeting/update-occurrence` | `meeting_date`, `meeting_id`, `meeting_meridiem`, `meeting_time`, `occurrence_id`, `timezone` |
| `delete_occurrence` | POST | `meeting/delete-meeting-occurrence` | — |
| `change_meeting_subscription` | POST | `meeting/changeSubscription` | `meeting_id`, `subscription_id` |
| `add_participants` | POST | `meeting/add-participants-to-meeting` | `meeting_id`, `participants` |

#### `client.account`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `get_user_details_from_token` | GET | `userdetails` | — |
| `get_dashboard` | POST | `customer/dashboard` | — |
| `change_password` | POST | `customer/changepassword` | `connewpwd`, `cpwd`, `newpwd` |
| `edit_profile` | POST | `customer/editprofile` | `email`, `mobile`, `name` |
| `get_user_details` | POST | `customer/user_details` | — |
| `set_theme_mode` | POST | `customer/theme_mode` | `theme_mode` |
| `get_parallel_meetings` | POST | `customer/parallelmeeting` | — |
| `get_current_subscription_features` | POST | `customer/currentSubscriptionFeatures` | — |
| `convert_to_free_account` | POST | `customer/convert_to_free_account` | — |
| `get_available_features` | POST | `customer/available_features` | — |
| `delete_account` | POST | `customer/delete_account` | `email` |
| `save_language_preference` | POST | `customer/save_language_preference` | `language` |
| `get_languages` | POST | `customer/getLanguages` | — |
| `save_voice_clone_preference` | POST | `customer/saveVoiceClonepreference` | `voiceClone` |

#### `client.utility`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `get_countries` | POST | `getCountrylist` | — |
| `get_timezones` | POST | `getTimezone` | — |

#### `client.contacts`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `add_contact` | POST | `customer/addcontact` | `email`, `firstname` |
| `edit_contact` | POST | `customer/editcontact` | `contact_id`, `email`, `firstname` |
| `delete_contact` | POST | `customer/deletecontact` | `contact_id` |
| `add_group` | POST | `customer/addgroup` | `name` |
| `edit_group` | POST | `customer/editgroup` | `group_id`, `name` |
| `delete_group` | POST | `customer/deletegroup` | `group_id` |
| `list_groups` | POST | `customer/groups` | — |
| `list_contacts` | POST | `customer/contacts` | — |
| `add_contact_to_group` | POST | `customer/addcontacttogroup` | `contact_id`, `group_id` |
| `list_group_contacts` | POST | `customer/groupcontacts` | `group_id` |
| `search_contacts` | POST | `meeting/getContactSearch` | `search_string` |
| `add_contacts_to_group` | POST | `customer/addmultiplecontactstogroup` | `contact_id`, `group_id` |
| `remove_contacts_from_group` | POST | `customer/removemultiplecontactsfromgroup` | `contact_id`, `group_id` |
| `import_group_contacts` | POST | `customer/importgroupcontacts` | `group_id` |
| `copy_contacts` | POST | `customer/copymultiplecontacts` | — |
| `move_contacts` | POST | `customer/movemultiplecontacts` | — |
| `assign_contacts` | POST | `customer/assign_contacts` | — |

#### `client.hosts`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `add_host` | POST | `customer/addhost` | `subscription_id`, `usercontact_id` |
| `edit_host` | POST | `customer/edithost` | `host_id`, `usercontact_id` |
| `delete_host` | POST | `customer/deletehost` | `host_id` |
| `list_hosts` | POST | `customer/hosts` | — |
| `list_host_permissions` | POST | `customer/hostpermissions` | — |
| `save_host_permissions` | POST | `customer/savehostpermissions` | `host_id` |
| `get_host_permissions` | POST | `customer/gethostpermissions` | `host_id` |

#### `client.subscriptions`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `my_subscription` | POST | `subscription/mysubscription` | — |
| `cancel_subscription` | POST | `subscription/cancelSubscription` | — |
| `resume_subscription` | POST | `subscription/resumeSubscription` | — |
| `refund_preview` | POST | `subscription/refundPreview` | — |
| `pause_subscription` | POST | `subscription/pauseSubscription` | `months` |
| `cancel_scheduled_change` | POST | `subscription/cancelScheduledChange` | — |
| `update_licence_quantity` | POST | `subscription/updateLicenceQty` | — |
| `update_subscription` | POST | `subscription/updateSubscription` | — |
| `list_user_subscriptions` | POST | `customer/list_user_subcriptions` | — |
| `switch_subscription` | POST | `customer/switch-subscription` | `subscription_id` |
| `default_subscription_meeting_invitation` | POST | `customer/default-subscription-meeting-invitation` | `subscription_id` |

#### `client.notifications`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `save_notification_settings` | POST | `customer/notifications` | `email_notification`, `participant_notify_email`, `push_notification`, `sms_notification` |
| `notification_centre` | POST | `customer/notification_centre` | — |
| `mark_notifications_read` | POST | `customer/notification_centre/read` | `ids` |
| `register_device` | POST | `customer/notification_centre/device` | `token` |

#### `client.storage`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `save_live_stream_settings` | POST | `customer/savelivestreamsettings` | — |
| `save_default_live_stream_settings` | POST | `customer/default_livestream_settings` | — |
| `save_dropbox_token` | POST | `customer/savedropboxtoken` | `dropbox_token`, `expires`, `meeting_id`, `refresh_token` |
| `save_one_drive_token` | POST | `customer/saveonedrivetoken` | `expires_in`, `meeting_id`, `onedrive_token`, `refresh_token` |
| `save_default_storage` | POST | `customer/save_default_storage` | `default_recording_storage` |
| `one_drive_auth` | POST | `customer/onedriveauth` | `code`, `code_verifier`, `grant_type`, `redirect_uri`, `refresh_token` |
| `logout_cloud_providers` | POST | `customer/logoutCloudProviders` | `provider` |

#### `client.recordings`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `list_recordings` | POST | `customer/videorecordinglist` | — |
| `delete_recording` | POST | `customer/deleterecording` | `recording_id` |
| `get_recording` | POST | `customer/getsinglerecording` | `recording_id` |
| `list_transcriptions` | POST | `customer/transcriptionslist` | — |
| `view_transcription` | POST | `customer/viewtranscription` | `transcription_id` |
| `get_transcription_quota` | POST | `customer/transcriptionquota` | — |

#### `client.analytics`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `list_analytics` | POST | `customer/analytics` | — |
| `usage_analytics` | POST | `customer/usage_analytics` | — |
| `meeting_analytics` | POST | `customer/meeting_analytics` | `meeting_id` |
| `meeting_feedback` | POST | `customer/meeting_feedback` | — |
| `meeting_analytics_v13` | POST | `/api/v1.3/customer/meeting_analytics` | `meeting_id` |

#### `client.webinars`

| Method | HTTP | Path | Required fields |
| --- | --- | --- | --- |
| `schedule_webinar` | POST | `webinar/schedule` | `startAt`, `endAt` |
| `view_webinar` | POST | `webinar/view` | `room` |
| `list_webinars` | POST | `webinar/list` | — |
| `delete_webinar` | POST | `webinar/delete` | `room` |
| `webinar_token` | POST | `webinar/token` | `room` |
| `create_registrant` | POST | `webinar/registrants/create` | `room`, `email`, `first_name` |
| `list_registrants` | POST | `webinar/registrants/list` | `room` |
| `view_registration` | POST | `webinar/registration/view` | — |
| `update_registration` | POST | `webinar/registration/update` 📎 | — |
| `upload_registration_media` | POST | `webinar/registration/media` 📎 | `kind`, `file` |
| `view_registrant` | POST | `webinar/registrants/view` | — |
| `delete_registrants` | POST | `webinar/registrants/delete` | — |
| `resend_registrant_email` | POST | `webinar/registrants/resend` | — |
| `import_registrants` | POST | `webinar/registrants/import` | — |
| `export_registrants` | POST | `webinar/registrants/export` 📄 | — |
| `list_webinar_payments` | POST | `webinar/payments/list` | — |
| `list_participants` | POST | `webinar/participants/list` | — |
| `add_participant` | POST | `webinar/participants/add` | `name`, `role` |
| `update_participant` | POST | `webinar/participants/update` | — |
| `remove_participant` | POST | `webinar/participants/remove` | — |
<!-- methods:end -->

### Running the tests

```bash
pip install -e ".[test]"
pytest
```

`tests/test_live.py` is an opt-in smoke test against a real account. It runs only when `MEETHOUR_CLIENT_ID`, `MEETHOUR_CLIENT_SECRET`, `MEETHOUR_USERNAME` and `MEETHOUR_PASSWORD` (and optionally `MEETHOUR_BASE_URL`) are set in the environment or in an uncommitted `.env` file, and it only calls read-only endpoints.

GitHub Actions (`.github/workflows/tests.yml`) runs the suite on Python 3.11 to 3.15, on Windows and macOS, against the oldest supported `requests`/`cryptography`, and checks that the wheel ships `py.typed`.

To change the endpoint list, edit `spec/endpoints.json` and run `python tools/generate.py`; it regenerates the endpoint code and the method table above.

Endpoints that only Meet Hour's own apps and conference servers use (sign-up, social login, SMS/email verification, moderator options, live participant counts, feature lists, recording and live-stream settings lookups) are private and not part of this SDK.


### Join Meeting via Javascript SDK

```
        <script src="https://api.meethour.io/libs/v2.4.6/external_api.min.js?apiKey=<APIKEY>"></script>
```

### `api = new MeetHourExternalAPI(domain, options)`

Config & User Interface Settings Parameters - Parameters - https://docs.v-empower.com/docs/MeetHour-API/281f2d9a6c539-generate-jwt

The next step for embedding Meet Hour is to create the Meet Hour API object.
Its constructor gets a number of options:

- **domain**: domain used to build the conference URL, 'meethour.io' for
  example.
- **options**: object with properties - the optional arguments:
  - **roomName**: (required) name of the room to join.
  - **apiKey**: (required). You will get API key from your Developer Page - https://portal.meethour.io/customer/developers. Make sure you are on our Developer or higher plan. - https://meethour.io/#pricing
  - **jwt**: (required - If you to start meeting or join or moderator) - https://docs.v-empower.com/docs/MeetHour-API/b3A6MzcwODk5MTQ-generate-jwt
  - **pcode**: (optional) Pass encrypted Meeting Password dynamically. Get this from API.
  - **width**: (optional) width for the iframe which will be created. If a number is specified it's treated as pixel units. If a string is specified the format is number followed by 'px', 'em', 'pt' or '%'.
  - **height**: (optional) height for the iframe which will be created. If a number is specified it's treated as pixel units. If a string is specified the format is number followed by 'px', 'em', 'pt' or '%'.
  - **parentNode**: (optional) HTML DOM Element where the iframe will be added as a child.
  - **noSSL**: (optional, defaults to true) Boolean indicating if the server should be contacted using HTTP or HTTPS.
  - **onload**: (optional) handler for the iframe onload event.
  - **invitees**: (optional) Array of objects containing information about new participants that will be invited in the call.
  - **devices**: (optional) A map containing information about the initial devices that will be used in the call.
  - **userInfo**: (optional) JS object containing information about the participant opening the meeting, such as `email`.

```Javascript Standard Example
<script src='https://api.meethour.io/libs/v2.4.6/external_api.min.js?apiKey=<APIKEY>'></script>
<div id="conference" style="height: 100%;"></div>
 <script>
        var domain = "meethour.io";
        var options = {
            roomName: "TestRoom", //Change to your Meeting ID
            parentNode: document.querySelector("#conference"),
            jwt: "",
            apiKey: "",
            pcode: "5b40602cfea7708895781a8cad71be5b",
            configOverwrite: {
                prejoinPageEnabled: true, // make this false to skip the prejoin page
                disableInviteFunctions: true,
            },
            interfaceConfigOverwrite: {
                applyMeetingSettings: true, // This is managed from this page - https://portal.meethour.io/customer/ui_settings
                disablePrejoinHeader: true,
                disablePrejoinFooter: true,
                SHOW_MEET_HOUR_WATERMARK: false,
                ENABLE_DESKTOP_DEEPLINK: false,
                HIDE_DEEP_LINKING_LOGO: true,
                MOBILE_APP_PROMO: false,
                ENABLE_MOBILE_BROWSER: true
            },

        };
        // Initialization of MeetHour External API
        var api = new MeetHourExternalAPI(domain, options);

 </script>
```

Example:

```javascript
const domain = "meethour.io";
const options = {
  roomName: "MeetHourExternalAPI",
  width: 700,
  height: 700,
  parentNode: document.querySelector("#meet"),
};
const api = new MeetHourExternalAPI(domain, options);
```

You can set the initial media devices for the call:

```javascript
const domain = 'meethour.io';
const options = {
    ...
    devices: {
        audioInput: '<deviceLabel>',
        audioOutput: '<deviceLabel>',
        videoInput: '<deviceLabel>'
    },
    ...
};
const api = new MeetHourExternalAPI(domain, options);
```

You can overwrite options set in [config.js] and [interface_config.js].
For example, to enable the filmstrip-only interface mode, you can use:

```javascript
const options = {
    ...
    interfaceConfigOverwrite: { filmStripOnly: true },
    ...
};
const api = new MeetHourExternalAPI(domain, options);
```

You can also pass a jwt token to Meet Hour:

```javascript
const options = {
   ...
   jwt: '<jwt_token>',
   noSsl: false,
   ...
};
const api = new MeetHourExternalAPI(domain, options);
```

You can set the userInfo(email, display name) for the call:

```javascript
var domain = "meethour.io";
var options = {
    ...
    userInfo: {
        email: 'email@meethourexamplemail.com',
        displayName: 'John Doe'
    }
}
var api = new MeetHourExternalAPI(domain, options);
```

### Controlling the embedded Meet Hour Conference

Device management `MeetHourExternalAPI` methods:

- **getAvailableDevices** - Retrieve a list of available devices.

```javascript
api.getAvailableDevices().then(devices => {
    devices = {
        audioInput: [{
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'audioinput'
            label: 'label'
        },....],
        audioOutput: [{
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'audioOutput'
            label: 'label'
        },....],
        videoInput: [{
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'videoInput'
            label: 'label'
        },....]
    }
    ...
});
```

- **getCurrentDevices** - Retrieve a list with the devices that are currently selected.

```javascript
api.getCurrentDevices().then(devices => {
    devices = {
        audioInput: {
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'videoInput'
            label: 'label'
        },
        audioOutput: {
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'videoInput'
            label: 'label'
        },
        videoInput: {
            deviceId: 'ID'
            groupId: 'grpID'
            kind: 'videoInput'
            label: 'label'
        }
    }
    ...
});
```

- **isDeviceChangeAvailable** - Resolves with true if the device change is available and with false if not.

```javascript
// The accepted deviceType values are - 'output', 'input' or undefined.
api.isDeviceChangeAvailable(deviceType).then(isDeviceChangeAvailable => {
    ...
});
```

- **isDeviceListAvailable** - Resolves with true if the device list is available and with false if not.

```javascript
api.isDeviceListAvailable().then(isDeviceListAvailable => {
    ...
});
```

- **isMultipleAudioInputSupported** - Resolves with true if multiple audio input is supported and with false if not.

```javascript
api.isMultipleAudioInputSupported().then(isMultipleAudioInputSupported => {
    ...
});
```

- **setAudioInputDevice** - Sets the audio input device to the one with the label or id that is passed.

```javascript
api.setAudioInputDevice(deviceLabel, deviceId);
```

- **setAudioOutputDevice** - Sets the audio output device to the one with the label or id that is passed.

```javascript
api.setAudioOutputDevice(deviceLabel, deviceId);
```

- **setVideoInputDevice** - Sets the video input device to the one with the label or id that is passed.

```javascript
api.setVideoInputDevice(deviceLabel, deviceId);
```

You can control the embedded Meet Hour conference using the `MeetHourExternalAPI` object by using `executeCommand`:

```javascript
api.executeCommand(command, ...arguments);
```

The `command` parameter is String object with the name of the command. The following commands are currently supported:

- **displayName** - Sets the display name of the local participant. This command requires one argument - the new display name to be set.

```javascript
api.executeCommand("displayName", "New Nickname");
```

- **password** - Sets the password for the room. This command requires one argument - the password name to be set.

```javascript
api.executeCommand("password", "The Password");
```

- **sendTones** - Play touch tones.

```javascript
api.executeCommand("sendTones", {
  tones: string, // The dial pad touch tones to play. For example, '12345#'.
  duration: number, // Optional. The number of milliseconds each tone should play. The default is 200.
  pause: number, // Optional. The number of milliseconds between each tone. The default is 200.
});
```

- **subject** - Sets the subject of the conference. This command requires one argument - the new subject to be set.

```javascript
api.executeCommand("subject", "New Conference Subject");
```

- **toggleAudio** - Mutes / unmutes the audio for the local participant. No arguments are required.

```javascript
api.executeCommand("toggleAudio");
```

- **toggleVideo** - Mutes / unmutes the video for the local participant. No arguments are required.

```javascript
api.executeCommand("toggleVideo");
```

- **toggleFilmStrip** - Hides / shows the filmstrip. No arguments are required.

```javascript
api.executeCommand("toggleFilmStrip");
```

- **toggleChat** - Hides / shows the chat. No arguments are required.

```javascript
api.executeCommand("toggleChat");
```

- **toggleShareScreen** - Starts / stops screen sharing. No arguments are required.

```javascript
api.executeCommand("toggleShareScreen");
```

- **toggleTileView** - Enter / exit tile view layout mode. No arguments are required.

```javascript
api.executeCommand("toggleTileView");
```

- **hangup** - Hangups the call. No arguments are required.

```javascript
api.executeCommand("hangup");
```

- **email** - Changes the local email address. This command requires one argument - the new email address to be set.

```javascript
api.executeCommand("email", "example@example.com");
```

- **avatarUrl** - Changes the local avatar URL. This command requires one argument - the new avatar URL to be set.

```javascript
api.executeCommand(
  "avatarUrl",
  "https://avatars0.githubusercontent.com/u/3671647",
);
```

- **sendEndpointTextMessage** - Sends a text message to another participant through the datachannels.

```javascript
api.executeCommand("receiverParticipantId", "text");
```

- **setVideoQuality** - Sets the send and receive video resolution. This command requires one argument - the resolution height to be set.

```javascript
api.executeCommand("setVideoQuality", 720);
```

You can also execute multiple commands using the `executeCommands` method:

```javascript
api.executeCommands(commands);
```

The `commands` parameter is an object with the names of the commands as keys and the arguments for the commands as values:

```javascript
api.executeCommands({
  displayName: ["nickname"],
  toggleAudio: [],
});
```

You can add event listeners to the embedded Meet Hour using the `addEventListener` method.
**NOTE: This method still exists but it is deprecated. MeetHourExternalAPI class extends [EventEmitter]. Use [EventEmitter] methods (`addListener` or `on`).**

```javascript
api.addEventListener(event, listener);
```

The `event` parameter is a String object with the name of the event.
The `listener` parameter is a Function object with one argument that will be notified when the event occurs with data related to the event.

The following events are currently supported:

- **cameraError** - event notifications about meethour-Meet having failed to access the camera. The listener will receive an object with the following structure:

```javascript
{
    type: string, // A constant representing the overall type of the error.
    message: string // Additional information about the error.
}
```

- **avatarChanged** - event notifications about avatar
  changes. The listener will receive an object with the following structure:

```javascript
{
    id: string, // the id of the participant that changed his avatar.
    avatarURL: string // the new avatar URL.
}
```

- **audioAvailabilityChanged** - event notifications about audio availability status changes. The listener will receive an object with the following structure:

```javascript
{
  available: boolean; // new available status - boolean
}
```

- **audioMuteStatusChanged** - event notifications about audio mute status changes. The listener will receive an object with the following structure:

```javascript
{
  muted: boolean; // new muted status - boolean
}
```

- **endpointTextMessageReceived** - event notifications about a text message received through datachannels.
  The listener will receive an object with the following structure:

```javascript
{
    senderInfo: {
        jid: string, // the jid of the sender
        id: string // the participant id of the sender
    },
    eventData: {
        name: string // the name of the datachannel event: `endpoint-text-message`
        text: string // the received text from the sender
    }
}
```

- **micError** - event notifications about meethour-Meet having failed to access the mic. The listener will receive an object with the following structure:

```javascript
{
    type: string, // A constant representing the overall type of the error.
    message: string // Additional information about the error.
}
```

- **screenSharingStatusChanged** - receives event notifications about turning on/off the local user screen sharing. The listener will receive object with the following structure:

```javascript
{
    on: boolean, //whether screen sharing is on
    details: {

        // From where the screen sharing is capturing, if known. Values which are
        // passed include 'window', 'screen', 'proxy', 'device'. The value undefined
        // will be passed if the source type is unknown or screen share is off.
        sourceType: string|undefined
    }
}
```

- **dominantSpeakerChanged** - receives event notifications about change in the dominant speaker. The listener will receive object with the following structure:

```javascript
{
  id: string; //participantId of the new dominant speaker
}
```

- **tileViewChanged** - event notifications about tile view layout mode being entered or exited. The listener will receive object with the following structure:

```javascript
{
    enabled: boolean, // whether tile view is not displayed or not
}
```

- **incomingMessage** - Event notifications about incoming
  messages. The listener will receive an object with the following structure:

```javascript
{
    from: string, // The id of the user that sent the message
    nick: string, // the nickname of the user that sent the message
    message: string // the text of the message
}
```

- **outgoingMessage** - Event notifications about outgoing
  messages. The listener will receive an object with the following structure:

```javascript
{
  message: string; // the text of the message
}
```

- **displayNameChange** - event notifications about display name
  changes. The listener will receive an object with the following structure:

```javascript
{
    id: string, // the id of the participant that changed his display name
    displayname: string // the new display name
}
```

- **deviceListChanged** - event notifications about device list changes. The listener will receive an object with the following structure:

```javascript
{
  devices: Object; // the new list of available devices.
}
```

NOTE: The devices object has the same format as the getAvailableDevices result format.

- **emailChange** - event notifications about email
  changes. The listener will receive an object with the following structure:

```javascript
{
    id: string, // the id of the participant that changed his email
    email: string // the new email
}
```

- **feedbackSubmitted** - event notifications about conference feedback submission

```javascript
{
  error: string; // The error which occurred during submission, if any.
}
```

- **filmstripDisplayChanged** - event notifications about the visibility of the filmstrip being updated.

```javascript
{
  visible: boolean; // Whether or not the filmstrip is displayed or hidden.
}
```

- **participantJoined** - event notifications about new participants who join the room. The listener will receive an object with the following structure:

```javascript
{
    id: string, // the id of the participant
    displayName: string // the display name of the participant
}
```

- **participantKickedOut** - event notifications about a participants being removed from the room. The listener will receive an object with the following structure:

```javascript
{
    kicked: {
        id: string, // the id of the participant removed from the room
        local: boolean // whether or not the participant is the local particiapnt
    },
    kicker: {
        id: string // the id of the participant who kicked out the other participant
    }
}
```

- **participantLeft** - event notifications about participants that leave the room. The listener will receive an object with the following structure:

```javascript
{
  id: string; // the id of the participant
}
```

- **participantRoleChanged** - event notification fired when the role of the local user has changed (none, moderator, participant). The listener will receive an object with the following structure:

```javascript
{
  id: string; // the id of the participant
  role: string; // the new role of the participant
}
```

- **passwordRequired** - event notifications fired when failing to join a room because it has a password.

- **videoConferenceJoined** - event notifications fired when the local user has joined the video conference. The listener will receive an object with the following structure:

```javascript
{
    roomName: string, // the room name of the conference
    id: string, // the id of the local participant
    displayName: string, // the display name of the local participant
    avatarURL: string // the avatar URL of the local participant
}
```

- **videoConferenceLeft** - event notifications fired when the local user has left the video conference. The listener will receive an object with the following structure:

```javascript
{
  roomName: string; // the room name of the conference
}
```

- **videoAvailabilityChanged** - event notifications about video availability status changes. The listener will receive an object with the following structure:

```javascript
{
  available: boolean; // new available status - boolean
}
```

- **videoMuteStatusChanged** - event notifications about video mute status changes. The listener will receive an object with the following structure:

```javascript
{
  muted: boolean; // new muted status - boolean
}
```

- **readyToClose** - event notification fired when Meet Hour is ready to be closed (hangup operations are completed).

- **subjectChange** - event notifications about subject of conference changes.
  The listener will receive an object with the following structure:

```javascript
{
  subject: string; // the new subject
}
```

- **suspendDetected** - event notifications about detecting suspend event in host computer.

You can also add multiple event listeners by using `addEventListeners`.
This method requires one argument of type Object. The object argument must
have the names of the events as keys and the listeners of the events as values.
**NOTE: This method still exists but it is deprecated. MeetHourExternalAPI class extends [EventEmitter]. Use [EventEmitter] methods.**

```javascript
function incomingMessageListener(object) {
  // ...
}

function outgoingMessageListener(object) {
  // ...
}

api.addEventListeners({
  incomingMessage: incomingMessageListener,
  outgoingMessage: outgoingMessageListener,
});
```

If you want to remove a listener you can use `removeEventListener` method with argument the name of the event.
**NOTE: This method still exists but it is deprecated. MeetHourExternalAPI class extends [EventEmitter]. Use [EventEmitter] methods( `removeListener`).**

```javascript
api.removeEventListener("incomingMessage");
```

If you want to remove more than one event you can use `removeEventListeners` method with an Array with the names of the events as an argument.
**NOTE: This method still exists but it is deprecated. MeetHourExternalAPI class extends [EventEmitter]. Use [EventEmitter] methods.**

```javascript
api.removeEventListeners(["incomingMessage", "outgoingMessageListener"]);
```

You can get the number of participants in the conference with the following API function:

```javascript
const numberOfParticipants = api.getNumberOfParticipants();
```

You can get the avatar URL of a participant in the conference with the following API function:

```javascript
const avatarURL = api.getAvatarURL(participantId);
```

You can get the display name of a participant in the conference with the following API function:

```javascript
const displayName = api.getDisplayName(participantId);
```

You can get the email of a participant in the conference with the following API function:

```javascript
const email = api.getEmail(participantId);
```

You can get the iframe HTML element where Meet Hour is loaded with the following API function:

```javascript
const iframe = api.getIFrame();
```

You can check whether the audio is muted with the following API function:

```javascript
api.isAudioMuted().then(muted => {
    ...
});
```

You can check whether the video is muted with the following API function:

```javascript
api.isVideoMuted().then(muted => {
    ...
});
```

You can check whether the audio is available with the following API function:

```javascript
api.isAudioAvailable().then(available => {
    ...
});
```

You can check whether the video is available with the following API function:

```javascript
api.isVideoAvailable().then(available => {
    ...
});
```

You can invite new participants to the call with the following API function:

```javascript
api.invite([ {...}, {...}, {...} ]).then(() => {
    // success
}).catch(() => {
    // failure
});
```
