"""Scale readings and calculated volume."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory

from .entity import KegEntity

MASS = SensorDeviceClass.WEIGHT
VOLUME = SensorDeviceClass.VOLUME_STORAGE
SENSORS = (
    ("volume", "Volume restant", "beer", "L", VOLUME, 2),
    ("niveau", "Niveau", "cup-water", "%", None, 1),
    (
        "debit_remplissage",
        "Débit de remplissage",
        "water-pump",
        "L/min",
        SensorDeviceClass.VOLUME_FLOW_RATE,
        2,
    ),
    ("poids", "Poids total", "scale", "kg", MASS, 2),
    ("poids_net", "Poids du liquide", "water", "kg", MASS, 2),
    ("tendance", "Tendance", "swap-vertical", None, None, None),
    ("variation", "Variation du volume", "delta", "L", None, 2),
    ("etat", "État", "information-outline", None, None, None),
    (
        "derniere_pesee",
        "Dernière pesée",
        "clock-outline",
        None,
        SensorDeviceClass.TIMESTAMP,
        None,
    ),
    ("lecture", "Lecture PLAATO", "scale-balance", "kg", MASS, 2),
    ("unite", "Unité PLAATO", "ruler", None, None, None),
    ("decalage", "Zéro logiciel", "scale-off", "kg", MASS, 3),
    ("coefficient", "Coefficient de correction", "tune", None, None, 6),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(KegSensor(entry, *spec) for spec in SENSORS)


class KegSensor(KegEntity, SensorEntity):
    def __init__(self, entry, key, name, icon, unit, device_class, digits):
        super().__init__(entry, key, name, icon)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_suggested_display_precision = digits
        if key in ("poids", "poids_net", "niveau", "volume", "debit_remplissage"):
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if key == "debit_remplissage":
            self._attr_suggested_unit_of_measurement = "L/min"
        if key in ("unite", "lecture", "decalage", "coefficient", "derniere_pesee"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self):
        return (
            self.key in ("etat", "derniere_pesee", "decalage", "coefficient")
            or super().available
        )

    @property
    def native_value(self):
        value = self.observable
        if isinstance(value, float):
            return round(value, 7 if self.key == "coefficient" else 3)
        return value
