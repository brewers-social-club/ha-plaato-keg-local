"""Common device and push subscription."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN


class KegEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry, key, name, icon):
        self.keg = entry.runtime_data
        self.key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_icon = f"mdi:{icon}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="PLAATO",
            name=entry.data["name"],
            model="Keg",
        )

    @property
    def suggested_object_id(self):
        return self.key

    @property
    def available(self):
        return self.keg.values["connexion"]

    @property
    def observable(self):
        return self.keg.values.get(self.key)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._last = (self.available, self.observable)
        self.keg.listeners.add(self._changed)
        self.async_on_remove(lambda: self.keg.listeners.discard(self._changed))

    @callback
    def _changed(self):
        state = (self.available, self.observable)
        if state != self._last:
            self._last = state
            self.async_write_ha_state()
