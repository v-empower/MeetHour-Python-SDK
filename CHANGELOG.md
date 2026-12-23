# Changelog

## 1.1.0 - 2026-12-22

### Added
- `MeetHourClient`, covering all 114 public endpoints in the catalogue, grouped by module (`client.meetings`, `client.contacts`, `client.webinars`, ...) and as flat methods.
- Client options: `base_url`, `api_version`, `timeout`, `access_token`, `client_id`/`client_secret`/`refresh_token`, `auto_refresh`, `session`, `user_agent`. All state is per instance.
- Auto-refresh: on HTTP 401 the client refreshes the token once and retries once, when it has a refresh token and client credentials.
- Client-side required-field checks (`MeetHourValidationError`); unknown keys are passed through.
- `MeetHourApiError` (`status`, `code`, `message`, `errors`, `body`) for HTTP ≥ 400 and for `"success": false`; `MeetHourNetworkError` for transport failures.
- `pymeethour.models`: a dataclass request type per endpoint.
- Webhooks: `verify_signature(raw_body, signature, secret)` (HMAC-SHA256, constant-time) and `parse_event(raw_body)`.
- `spec/endpoints.json`, `tools/generate.py`, and a pytest suite (catalogue coverage, URL building, headers, errors, auto-refresh, webhooks, legacy API, opt-in live smoke test).
- `py.typed` and type hints.
- Webinar registration: `view_registration`, `update_registration` (optional `banner` upload) and `upload_registration_media` (`kind` image/photo/video, `file`). Registrants: `view_registrant`, `delete_registrants`, `resend_registrant_email`, `import_registrants` and `export_registrants` (returns the CSV as a string). Payments: `list_webinar_payments`. Participants: `list_participants`, `add_participant`, `update_participant` and `remove_participant`; these work once the server ships portal PR #1581.
- `schedule_webinar` takes optional `registration` and `notify` (default false).
- `pymeethour.webinar`: typed registration settings (`RegistrationSettings`, `RegistrationFields`, `RegistrationQuestion`, `LandingPage`, `AgendaItem`, `Speaker`, `LandingHost`, `FaqItem`, `WebinarPrice` with the amount in major units). Nested models are serialised at any depth.
- File uploads: a file field takes a path, an open binary file, bytes or a `(filename, content[, content_type])` tuple. It is sent as `multipart/form-data` with the other fields in bracket notation, and streams are resent from the start on the auto-refresh retry.
- Text responses: endpoints marked `response: "text"` return the body as a string (decoded as UTF-8 unless a charset is given). Errors still raise `MeetHourApiError`.
- Optional `presentation_mode`, `share_audio` and `share_video` (1/0) on `schedule_meeting`, `edit_meeting` and `edit_personal_meeting`, including the 1.0.x `ScheduleMeeting` and `EditMeeting` types; sent only when set. Left out on schedule means on, left out on edit means unchanged. They need the server release that adds them; an older server ignores them.
- GitHub Actions test matrix: Python 3.11 to 3.15 on Linux, plus Windows, macOS and an oldest-dependencies job.

### Changed
- `MHApiService` is now a deprecated subclass of `MeetHourClient`; its 1.0.x methods keep their signatures. On it, `contacts` stays the 1.0.x method and the contacts module is `contacts_module`.
- Errors raise instead of being printed with `None` returned.
- The base URL is per instance instead of the hard-coded class attribute.
- Requires Python 3.11 or newer (3.10 and older are end of life); tested on 3.11 to 3.15. Metadata moved to the standard `[project]` table, built with `poetry-core` 2.
- `weeklyWeekDays` is always sent as an array; a single day is wrapped in a list, including from the 1.0.x `ScheduleMeeting` type.

### Fixed
- Forgot password posts to `/api/v1.2/forgotpassword`.
- `get_timezones` and `get_countries` send the bearer token; the API answers 401 without it.
- `login` and `refresh_token` raise `MeetHourApiError` when the response has no `access_token`. Wrong credentials come back as HTTP 200 with `{"error": "invalid_grant", ...}`. The error keeps the status as received and takes its message from `error_description`, `message` or `error`.
- `add_contacts_to_group` / `remove_contacts_from_group` send `contact_id` as an array; a single ID is wrapped in a list.
- 1.0.x `ArchiveMeetings` sends `meeting_id` (the Meet Hour meeting ID); `ArchiveMeetings(id=...)` and `.id` still work, and `send_calendar_invite` is optional (from PR #9).
- 1.0.x `EditMeeting` sends `endBy`, the API's field; it sent `end_by`, which the API ignores. The `end_by` keyword and attribute still work and are sent as `endBy` (from PR #9).
- 1.0.x `ScheduleMeeting` sends `meeting_agenda` when set; it was accepted and dropped (from PR #9).
- `timeout` also takes a `(connect, read)` tuple, as in `requests`; `MHApiService.DEFAULT_TIMEOUT` is 30 seconds (from PR #9).
- README: pre-requisites with the free trial (2 days without a card, or 5 days if you add a card).

### Removed
- Visitors mode on meetings: `enable_visitors_mode`, `visitors_toggle_mode` and `visitors_auto_promote` are no longer offered by `schedule_meeting` / `edit_meeting`. The API accepts and ignores them (v-empower/MeetHour-Dashboard-Laravel#1579). The 1.0.x `ScheduleMeeting` / `EditMeeting` types never had them, so no signature changes. Webinar `setup.visitors` and `visitorsToggleMode` on `schedule_webinar` are unchanged.
- Committed `.DS_Store` files (now ignored).
