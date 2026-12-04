"""Select for the active Calendar Mirror source."""
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CalendarMirrorSourceSelect(coordinator)])


class CalendarMirrorSourceSelect(CoordinatorEntity, SelectEntity):
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_name = "Calendar Mirror Source"
        self._attr_unique_id = "calendar_mirror_source"

    @property
    def options(self):
        return self.coordinator.source_names

    @property
    def current_option(self):
        return self.coordinator.selected_source

    async def async_select_option(self, option: str):
        self.coordinator.selected_source = option
        await self.coordinator.async_request_refresh()
