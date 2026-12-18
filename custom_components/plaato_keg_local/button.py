"""Local calibration controls and an explicit switch to metric mass mode."""

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .entity import KegEntity

BUTTONS = (
    ("zero", "Zéro plateau vide", "scale-off"),
    ("fut_vide", "Peser le fût vide", "keg"),
    ("mode_kg", "Passer en kg", "weight-kilogram"),
    ("tester_alerte", "Tester l’alerte sur l’enceinte", "volume-high"),
    ("etalonnage", "Étalonner avec la masse de référence", "scale-balance"),
    ("reinitialiser", "Effacer les corrections locales", "restore"),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(KegButton(entry, *spec) for spec in BUTTONS)


class KegButton(KegEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self):
        return self.key == "tester_alerte" or super().available

    async def async_press(self):
        await self.keg.press(self.key)
