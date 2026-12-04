"""Config flow for Calendar Mirror."""
import logging

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import aiohttp_client
from homeassistant.const import CONF_URL

from .const import (
    CONF_ADMIN_URL,
    CONF_TOKEN,
    CONF_WEEK_SOURCE,
    DEFAULT_ADMIN_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SCAN_INTERVAL,
    API_CALENDARS,
)

_LOGGER = logging.getLogger(__name__)


async def _validate(hass: HomeAssistant, admin_url: str, token: str) -> tuple[bool, str | None]:
    """Check the admin token works before committing the entry.

    Returns (ok, error_key). error_key is None on success.
    """
    session = aiohttp_client.async_get_clientsession(hass)
    headers = {"Authorization": f"Bearer {token.strip()}"}
    url = f"{admin_url.rstrip('/')}{API_CALENDARS}"
    try:
        async with session.get(url, headers=headers, timeout=10) as resp:
            _LOGGER.debug("calendar_mirror validate %s -> HTTP %s", url, resp.status)
            if resp.status == 200:
                return True, None
            if resp.status == 401:
                return False, "invalid_auth"
            return False, "cannot_connect"
    except Exception as err:  # noqa: BLE001 - surface every failure mode
        _LOGGER.error("calendar_mirror validate failed for %s: %s", url, err)
        return False, "cannot_connect"


class CalendarMirrorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Calendar Mirror."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        errors = {}
        if user_input is not None:
            ok, error = await _validate(
                self.hass,
                user_input[CONF_ADMIN_URL],
                user_input[CONF_TOKEN],
            )
            if ok:
                user_input[CONF_TOKEN] = user_input[CONF_TOKEN].strip()
                return self.async_create_entry(title="Calendar Mirror", data=user_input)
            errors["base"] = error or "cannot_connect"
            _LOGGER.error(
                "calendar_mirror config flow failed (url=%s): %s",
                user_input.get(CONF_ADMIN_URL),
                errors["base"],
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADMIN_URL, default=DEFAULT_ADMIN_URL): str,
                    vol.Required(CONF_TOKEN): str,
                    vol.Optional(
                        SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                    ): vol.All(vol.Coerce(int), vol.Range(min=300, max=86400)),
                }
            ),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return CalendarMirrorOptionsFlow(config_entry)


class CalendarMirrorOptionsFlow(config_entries.OptionsFlow):
    """Options flow for Calendar Mirror (pin the week source)."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_WEEK_SOURCE, "")
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_WEEK_SOURCE, default=current): str,
                }
            ),
        )
