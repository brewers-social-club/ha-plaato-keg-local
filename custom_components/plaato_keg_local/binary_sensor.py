"""Expose the live TCP link, independent of how often the weight changes."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory

from .entity import KegEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            Connection(entry, "connexion", "Connexion", "wifi"),
            FillAlert(
                entry,
                "alerte_remplissage",
                "Alerte de remplissage",
                "bell-ring-outline",
            ),
        ]
    )


class FillAlert(KegEntity, BinarySensorEntity):
    @property
    def is_on(self):
        return self.observable


class Connection(KegEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self):
        return True

    @property
    def is_on(self):
        return self.observable
