"""Bridge the local TCP session to a Home Assistant device."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from homeassistant.components.media_player.const import MediaPlayerEntityFeature
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .const import CHIME_PATH
from .weighing import Scale

_LOGGER = logging.getLogger(__name__)


class Keg:
    def __init__(self, hass, entry, listener):
        self.hass = hass
        self.entry = entry
        self.listener = listener
        self.count = 0
        self.scale = Scale(entry.data["settings"])
        self.values = self.scale.snapshot()
        self.listeners = set()
        self.flush_handle = self.motion_handle = None
        self.switching = False
        self.closed = False
        self.remove = listener.add(entry.data["token"], self)

    @callback
    def connection(self, online):
        if online:
            self.count = 0
        self.scale.connect(online)
        self._flush()

    @callback
    def receive(self, pin, value):
        if self.switching:
            return
        if pin == 51:
            self.count += 1
        # Consolidate bursts for the recorder. All samples enter the motion detector.
        updated = self.scale.receive(
            pin, value, self.hass.loop.time(), datetime.now(UTC)
        )
        if updated and self.scale.filling.active != bool(
            self.values["alerte_remplissage"]
        ):
            # Deliver both edges even in a burst of packets within a single flush interval.
            self._flush()
            return
        if updated and not self.flush_handle:
            self.flush_handle = self.hass.loop.call_later(0.20, self._flush)

    @callback
    def _flush(self):
        for handle in (self.motion_handle, self.flush_handle):
            if handle:
                handle.cancel()
        self.motion_handle = self.flush_handle = None
        if self.closed:
            return
        self.scale.motion.settle(self.hass.loop.time(), self.scale.net)
        if self.scale.motion.until is not None:
            self.motion_handle = self.hass.loop.call_at(
                self.scale.motion.until + 0.01, self._flush
            )
        previous = self.values["alerte_remplissage"]
        self.values = self.scale.snapshot()
        for listener in tuple(self.listeners):
            listener()
        if (
            self.values["alerte_remplissage"]
            and not previous
            and self.entry.options.get("lecteur")
        ):
            self.entry.async_create_background_task(
                self.hass, self._alert(), "PLAATO Keg filling alert"
            )

    async def _alert(self):
        try:
            await self._play()
        except HomeAssistantError as exc:
            _LOGGER.warning("Alerte PLAATO non lue sur l’enceinte. %s", exc)

    async def _play(self):
        """Send the packaged chime over the LAN. Do not change the player's volume."""
        player = self.entry.options.get("lecteur")
        if not player:
            raise HomeAssistantError(
                "Choisis d’abord une enceinte dans les options de PLAATO Keg Local."
            )
        state = self.hass.states.get(player)
        if not state or state.state in ("unavailable", "unknown"):
            raise HomeAssistantError(
                "Enceinte indisponible. Vérifie le lecteur dans les options."
            )
        try:
            url = get_url(self.hass, allow_external=False, allow_cloud=False)
        except NoURLAvailableError as exc:
            raise HomeAssistantError(
                "Renseigne l’URL interne de Home Assistant dans les paramètres réseau."
            ) from exc
        data = {
            "entity_id": player,
            "media_content_type": "music",
            "media_content_id": url.rstrip("/") + CHIME_PATH,
        }
        if (
            state.attributes.get("supported_features") or 0
        ) & MediaPlayerEntityFeature.MEDIA_ANNOUNCE:
            data["announce"] = True
        try:
            async with asyncio.timeout(10):
                await self.hass.services.async_call(
                    "media_player", "play_media", data, blocking=True
                )
        except (TimeoutError, OSError) as exc:
            raise HomeAssistantError("L’enceinte n’a pas répondu.") from exc

    @callback
    def _save(self):
        data = {**self.entry.data, "settings": dict(self.scale.settings)}
        self.hass.config_entries.async_update_entry(self.entry, data=data)
        self._flush()

    @callback
    def update_number(self, key, value):
        try:
            self.scale.set_parameter(key, value)
        except ValueError as exc:
            raise HomeAssistantError(str(exc)) from exc
        self._save()

    async def press(self, action):
        if action == "tester_alerte":
            await self._play()
            return
        if self.switching:
            raise HomeAssistantError("Changement de mode en cours.")
        if action == "mode_kg":
            if not self.scale.online:
                raise HomeAssistantError("Balance hors ligne.")
            self.switching = True
            self.scale.connect(True)
            self._flush()
            try:
                await self.listener.set_metric_weight(self.entry.data["token"])
            except (OSError, TimeoutError) as exc:
                raise HomeAssistantError(
                    "Échec du passage en kg. Vérifie la connexion."
                ) from exc
            finally:
                self.switching = False
            return
        if action == "reinitialiser":
            self.scale.reset_corrections()
        else:
            try:
                self.scale.capture(action, self.hass.loop.time())
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
        self._save()

    @callback
    def close(self):
        self.closed = True
        self.remove()
        self._flush()
        self.listeners.clear()
