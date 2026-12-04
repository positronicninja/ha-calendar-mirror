"""Sensors for Calendar Mirror."""
from homeassistant.components.sensor import SensorEntity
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
    async_add_entities([
        CalendarMirrorSourcesSensor(coordinator),
        CalendarMirrorWeekSensor(coordinator),
        CalendarMirrorRjWeekSensor(coordinator),
    ])


class CalendarMirrorSourcesSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_name = "Calendar Mirror Sources"
        self._attr_unique_id = "calendar_mirror_sources"

    @property
    def native_value(self):
        return len(self.coordinator.sources)

    @property
    def extra_state_attributes(self):
        return {"sources": self.coordinator.sources}


class CalendarMirrorWeekSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_name = "Calendar Mirror Week"
        self._attr_unique_id = "calendar_mirror_week"

    @property
    def native_value(self):
        return len(self._week())

    @property
    def extra_state_attributes(self):
        return {"items": self._week()}

    def _week(self):
        return getattr(self.coordinator, "_week_cache", [])


class CalendarMirrorRjWeekSensor(CoordinatorEntity, SensorEntity):
    """Dedicated week sensor always pinned to the RJ Hawkey source.

    Separate from the select-driven week sensor so a standalone card can show
    RJ's week without affecting the mirror card's source selection.
    """

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_name = "Calendar Mirror RJ Week"
        self._attr_unique_id = "calendar_mirror_week_rj"

    @property
    def native_value(self):
        return len(self._week())

    @property
    def extra_state_attributes(self):
        return {"items": self._week()}

    def _week(self):
        return getattr(self.coordinator, "_pinned_week_cache", [])
