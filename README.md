# Calendar Mirror

Home Assistant integration for the **calendar-mirror** service, which mirrors
webcal/ICS calendar feeds into a local cache and serves them at stable URLs.
This integration brings the mirror's sources and current-week view into HA with
no YAML.

## Features

- **Config flow** — add the integration from the UI, paste the admin token, done.
- **Sensors**
  - `sensor.calendar_mirror_sources` — mirrored sources and their status
  - `sensor.calendar_mirror_week` — current week events (date/time) for the selected source
- **Select** — `select.calendar_mirror_source` chooses which source the week view shows.
- **Services**
  - `calendar_mirror.upsert` — add/update a source
  - `calendar_mirror.delete` — remove a source
  - `calendar_mirror.set_source` — change the active source

## Install

Install this repository from the Home Assistant Marketplace using **Add from link**:

```
https://github.com/positronicninja/ha-calendar-mirror
```

Then, in **Settings → Devices & Services → Add Integration → "Calendar Mirror"**,
enter the admin URL (e.g. `https://calendar-admin.example.com`) and the admin token.
The token is stored only in the integration's config entry.

> The admin URL is the token-gated endpoint of your calendar-mirror service. It
> should be private to your network; do not expose it publicly.

## Resources

The frontend card (`calendar-mirror-card.js`) can be served by your mirror service
as a static asset (e.g. at `https://calendar.example.com/static/calendar-mirror-card.js`).

Add it as a dashboard resource (type: JavaScript Module), then add a card with `type: custom:calendar-mirror-card`.

## Admin endpoint

The admin API should be reachable only from your private network and every request
requires `Authorization: Bearer <token>`. The public host should serve only the
cached `.ics` files (`GET /calendars/<name>.ics`) and the static card JS.

## Home Assistant requirements

- Home Assistant 2026.11 or newer (for the built-in Marketplace).

## Test

```
cd custom_components/calendar_mirror
python3 -m py_compile *.py
```
