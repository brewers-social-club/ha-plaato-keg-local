"""PLAATO Keg Local. One receiver per local port and one device per config entry."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CARD_PATH, CHIME_PATH, DOMAIN, VERSION
from .protocol import Listener
from .runtime import Keg

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER]


async def async_setup(hass, config):
    pool = hass.data[DOMAIN] = {"servers": {}, "lock": asyncio.Lock()}

    async def stop(_event):
        async with pool["lock"]:
            for server in pool["servers"].values():
                await server.close()
            pool["servers"].clear()

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
    if "http" in hass.config.components:
        from homeassistant.components.http import StaticPathConfig

        try:
            path = Path(__file__).parent / "frontend"
            await hass.http.async_register_static_paths(
                [
                    StaticPathConfig(
                        CARD_PATH, str(path / "plaato-keg-local.js"), False
                    ),
                    StaticPathConfig(CHIME_PATH, str(path / "alerte.wav"), False),
                ]
            )
            if "frontend" in hass.config.components:
                from homeassistant.components import frontend

                frontend.add_extra_js_url(hass, CARD_PATH + "?v=" + VERSION)
        except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
            _LOGGER.warning(
                "Carte PLAATO non chargée. Les entités restent utilisables.",
                exc_info=True,
            )
    return True


async def async_setup_entry(hass, entry):
    pool = hass.data[DOMAIN]
    port = entry.data["port"]
    async with pool["lock"]:
        if port not in pool["servers"]:
            server = Listener()
            try:
                await server.start(port)
            except OSError as exc:
                raise ConfigEntryNotReady(
                    f"Port TCP {port} indisponible. Reconfigure le port."
                ) from exc
            pool["servers"][port] = server
        entry.runtime_data = Keg(hass, entry, pool["servers"][port])
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        await _release(hass, entry)
        raise
    return True


async def _release(hass, entry):
    pool = hass.data[DOMAIN]
    async with pool["lock"]:
        entry.runtime_data.close()
        listener = entry.runtime_data.listener
        if not listener.targets:
            for number, server in tuple(pool["servers"].items()):
                if server is listener:
                    pool["servers"].pop(number)
                    await server.close()


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await _release(hass, entry)
        return True
    return False
