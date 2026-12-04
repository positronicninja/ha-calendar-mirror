"""Calendar Mirror integration."""
import logging
import urllib.parse
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ATTR_CADENCE_HOURS,
    ATTR_NAME,
    ATTR_URL,
    CONF_ADMIN_URL,
    CONF_TOKEN,
    CONF_WEEK_SOURCE,
    DOMAIN,
    SCAN_INTERVAL,
    SERVICE_DELETE,
    SERVICE_SET_SOURCE,
    SERVICE_UPDATE,
    SERVICE_UPSERT,
    API_CALENDARS,
    API_WEEK,
    DEFAULT_SOURCE,
    DEFAULT_PINNED_WEEK_SOURCE,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.SELECT, Platform.CALENDAR]


class CalendarMirrorCoordinator(DataUpdateCoordinator):
    """Fetch calendar mirror state from the admin API."""

    def __init__(self, hass: HomeAssistant, admin_url: str, token: str, scan_interval: int, week_source: str = ""):
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.admin_url = admin_url.rstrip("/")
        self.token = token
        self.sources = []
        self.source_names = []
        self.selected_source = DEFAULT_SOURCE
        # If set (options flow), the week sensor is pinned to this source rather
        # than following the select. Empty means follow the select.
        self.week_source = week_source
        self._week_cache = []
        # Dedicated cache for the separate pinned-week sensor (RJ).
        self._pinned_week_cache = []

    async def _async_update_data(self):
        session = aiohttp_client.async_get_clientsession(self.hass)
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            async with session.get(f"{self.admin_url}{API_CALENDARS}", headers=headers, timeout=10) as resp:
                if resp.status != 200:
                    raise UpdateFailed(f"admin API returned {resp.status}")
                self.sources = await resp.json()
        except Exception as err:
            raise UpdateFailed(f"failed fetching sources: {err}") from err
        self.source_names = [s["name"] for s in self.sources]
        if self.selected_source not in self.source_names and self.source_names:
            self.selected_source = self.source_names[0]
        # Refresh the week list for the selected source and the dedicated pinned
        # (RJ) source.
        self._week_cache = await self._get_week_for(self.week_source or self.selected_source)
        self._pinned_week_cache = await self._get_week_for(DEFAULT_PINNED_WEEK_SOURCE)
        return self.sources

    async def _get_week_for(self, source):
        session = aiohttp_client.async_get_clientsession(self.hass)
        headers = {"Authorization": f"Bearer {self.token}"}
        url = f"{self.admin_url}{API_WEEK.format(name=urllib.parse.quote(source))}"
        try:
            async with session.get(url, headers=headers, timeout=10) as resp:
                if resp.status != 200:
                    return []
                return await resp.json()
        except Exception:
            return []

    async def upsert(self, name, url, cadence_hours):
        session = aiohttp_client.async_get_clientsession(self.hass)
        headers = {"Authorization": f"Bearer {self.token}"}
        payload = {
            "name": name,
            "url": url,
            "cadence_hours": int(cadence_hours),
            "path": f"/calendars/{name}.ics",
        }
        async with session.post(
            f"{self.admin_url}{API_CALENDARS}", json=payload, headers=headers, timeout=10
        ) as resp:
            if resp.status != 200:
                raise ServiceValidationError(f"upsert failed: {resp.status}")
        await self.async_refresh()

    async def delete(self, name):
        session = aiohttp_client.async_get_clientsession(self.hass)
        headers = {"Authorization": f"Bearer {self.token}"}
        async with session.delete(
            f"{self.admin_url}{API_CALENDARS}/{urllib.parse.quote(name)}", headers=headers, timeout=10
        ) as resp:
            if resp.status != 200:
                raise ServiceValidationError(f"delete failed: {resp.status}")
        await self.async_refresh()

    async def update(self, name, url=None, cadence_hours=None):
        session = aiohttp_client.async_get_clientsession(self.hass)
        headers = {"Authorization": f"Bearer {self.token}"}
        payload = {}
        if url is not None:
            payload["url"] = url
        if cadence_hours is not None:
            payload["cadence_hours"] = int(cadence_hours)
        async with session.put(
            f"{self.admin_url}{API_CALENDARS}/{urllib.parse.quote(name)}",
            json=payload,
            headers=headers,
            timeout=10,
        ) as resp:
            if resp.status != 200:
                raise ServiceValidationError(f"update failed: {resp.status}")
        await self.async_refresh()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})
    coordinator = CalendarMirrorCoordinator(
        hass,
        entry.data[CONF_ADMIN_URL],
        entry.data[CONF_TOKEN],
        entry.data.get(SCAN_INTERVAL, 1800),
        week_source=(entry.options or entry.data).get(CONF_WEEK_SOURCE, ""),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _upsert(call: ServiceCall):
        await coordinator.upsert(
            call.data[ATTR_NAME],
            call.data[ATTR_URL],
            call.data[ATTR_CADENCE_HOURS],
        )

    async def _delete(call: ServiceCall):
        await coordinator.delete(call.data[ATTR_NAME])

    async def _update(call: ServiceCall):
        await coordinator.update(
            call.data[ATTR_NAME],
            url=call.data.get(ATTR_URL),
            cadence_hours=call.data.get(ATTR_CADENCE_HOURS),
        )

    async def _set_source(call: ServiceCall):
        name = call.data[ATTR_NAME]
        if name not in coordinator.source_names:
            raise ServiceValidationError(f"source {name} not present")
        coordinator.selected_source = name
        await coordinator.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_UPSERT, _upsert)
    hass.services.async_register(DOMAIN, SERVICE_UPDATE, _update)
    hass.services.async_register(DOMAIN, SERVICE_DELETE, _delete)
    hass.services.async_register(DOMAIN, SERVICE_SET_SOURCE, _set_source)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
