"""Config flow for Calendar Mirror."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import aiohttp_client

from .const import (
    CONF_ADMIN_URL,
    CONF_TOKEN,
    DEFAULT_ADMIN_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SCAN_INTERVAL,
    API_CALENDARS,
)


async def _validate(hass: HomeAssistant, admin_url: str, token: str) -> bool:
    """Check the admin token works before committing the entry."""
    session = aiohttp_client.async_get_clientsession(hass)
    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with session.get(f"{admin_url.rstrip('/')}{API_CALENDARS}", headers=headers, timeout=10) as resp:
            return resp.status == 200
    except Exception:
        return False


class CalendarMirrorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Calendar Mirror."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        errors = {}
        if user_input is not None:
            if await _validate(
                self.hass,
                user_input[CONF_ADMIN_URL],
                user_input[CONF_TOKEN],
            ):
                return self.async_create_entry(title="Calendar Mirror", data=user_input)
            errors["base"] = "cannot_connect"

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
