"""Persistent, local settings, editable from the device page."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory

from .entity import KegEntity
from .weighing import PARAMETERS

NUMBERS = (
    ("capacite", "Capacité du fût", "keg", "L"),
    ("densite", "Masse volumique", "water-percent", "kg/L"),
    ("tare", "Tare du fût", "scale", "kg"),
    ("seuil", "Seuil de mouvement", "swap-vertical", "g"),
    ("seuil_alerte", "Seuil d’alerte de remplissage", "bell-ring-outline", "L"),
    ("reference", "Masse de référence", "weight-kilogram", "kg"),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(KegNumber(entry, *spec) for spec in NUMBERS)


class KegNumber(KegEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX

    def __init__(self, entry, key, name, icon, unit):
        super().__init__(entry, key, name, icon)
        _, low, high, step = PARAMETERS[key]
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit

    @property
    def available(self):
        return True

    @property
    def observable(self):
        # Republish the range too when changing to a different size of keg.
        return (self.native_value, self.native_max_value)

    @property
    def native_max_value(self):
        if self.key == "seuil_alerte":
            return self.keg.scale.settings["capacite"]
        return self._attr_native_max_value

    @property
    def native_value(self):
        return self.keg.scale.settings[self.key]

    async def async_set_native_value(self, value):
        self.keg.update_number(self.key, value)
