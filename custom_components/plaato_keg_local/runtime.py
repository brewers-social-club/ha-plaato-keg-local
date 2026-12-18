"""Bridge the local TCP session to a Home Assistant device."""

from __future__ import annotations

from datetime import UTC, datetime

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError

from .weighing import Scale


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
        self.values = self.scale.snapshot()
        for listener in tuple(self.listeners):
            listener()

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
            self.scale.settings.update(
                gain=1.0, zero=None, tare=0.0, offset_plaato=None
            )
            self.scale.set_parameter("tare", 0.0)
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
