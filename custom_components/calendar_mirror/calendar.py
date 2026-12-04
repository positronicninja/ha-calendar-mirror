"""Calendar entity exposing a mirrored source's events (used by calendar cards).

Reads events from the mirror's admin /api/calendars/<name>/events endpoint over
the configured date range, so any HA calendar card (including Cupertino
Widgets) can display them.
"""
import datetime
import urllib.parse

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DEFAULT_PINNED_WEEK_SOURCE


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    # Expose one calendar entity per mirrored source, so any source can be shown
    # in a calendar card. The pinned source is the one we care most about.
    entities = [CalendarMirrorCalendar(coordinator, s["name"]) for s in coordinator.sources]
    async_add_entities(entities)


class CalendarMirrorCalendar(CalendarEntity):
    """Calendar entity for one mirrored source."""

    def __init__(self, coordinator, source):
        self._coordinator = coordinator
        self._source = source
        self._attr_name = f"Calendar Mirror {source}"
        self._attr_unique_id = f"calendar_mirror_calendar_{source.lower()}"

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._source)},
            "name": f"Calendar Mirror {self._source}",
            "manufacturer": "homelab",
        }

    @property
    def event(self):
        """The current/next event; required by CalendarEntity state write."""
        # We serve a read-only mirror; returning None means "no current event"
        # and lets HA write a valid (empty) state.
        return None

    async def async_get_events(self, hass, start_date, end_date):
        session = aiohttp_client.async_get_clientsession(hass)
        headers = {"Authorization": f"Bearer {self._coordinator.token}"}
        url = (
            f"{self._coordinator.admin_url}/api/calendars/"
            f"{urllib.parse.quote(self._source)}/events"
            f"?start={start_date.date().isoformat()}&end={end_date.date().isoformat()}"
        )
        try:
            async with session.get(url, headers=headers, timeout=10) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
        except Exception:
            return []
        events = []
        for e in data:
            start = e.get("start")
            end = e.get("end")
            if not start:
                continue
            all_day = bool(e.get("all_day"))
            if all_day:
                # All-day events use date objects; HA infers all-day from this.
                try:
                    start_dt = datetime.date.fromisoformat(start[:10])
                except ValueError:
                    continue
                end_dt = None
                if end:
                    try:
                        end_dt = datetime.date.fromisoformat(end[:10])
                    except ValueError:
                        end_dt = None
            else:
                try:
                    start_dt = datetime.datetime.fromisoformat(start)
                except ValueError:
                    continue
                # HA requires tz-aware datetimes; default naive times to UTC.
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=datetime.timezone.utc)
                end_dt = None
                if end:
                    try:
                        end_dt = datetime.datetime.fromisoformat(end)
                        if end_dt.tzinfo is None:
                            end_dt = end_dt.replace(tzinfo=datetime.timezone.utc)
                    except ValueError:
                        end_dt = None
            events.append(
                CalendarEvent(
                    summary=e.get("summary", ""),
                    start=start_dt,
                    end=end_dt or start_dt,
                )
            )
        return events
