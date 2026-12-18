"""Local PLAATO Keg pairing and connection settings."""

from __future__ import annotations

import asyncio
import secrets

from homeassistant import config_entries, data_entry_flow
from homeassistant.components.network import async_get_source_ip
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import selector
from homeassistant.util import slugify

if hasattr(data_entry_flow, "probatio"):
    import probatio as vol
else:
    import voluptuous as vol

from .const import DEFAULT_PORT, DOMAIN
from .weighing import PARAMETERS


def _number(low, high, step, unit=None):
    cfg = {
        "min": low,
        "max": high,
        "step": step if step >= 0.001 else "any",
        "mode": "box",
    }
    if unit:
        cfg["unit_of_measurement"] = unit
    return selector.NumberSelector(selector.NumberSelectorConfig(**cfg))


def _port_field(port):
    return {vol.Required("port", default=port): _number(1024, 65535, 1)}


class PlaatoFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Each scale gets an independent random key, even on a shared port."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SpeakerOptions()

    async def _endpoint(self, data):
        try:
            ip = await async_get_source_ip(self.hass)
        except (HomeAssistantError, OSError):
            ip = "IP LAN de Home Assistant"
        return {"ip": ip, "port": str(data["port"]), "token": data["token"]}

    async def _port_ok(self, port):
        if port in self.hass.data.get(DOMAIN, {}).get("servers", {}):
            return True
        try:
            server = await asyncio.start_server(
                lambda _r, w: w.close(), "0.0.0.0", port, start_serving=False
            )
            server.close()
            await server.wait_closed()
        except OSError:
            return False
        return True

    async def async_step_user(self, user_input=None):
        errors = {}
        names = {slugify(e.data["name"]) for e in self._async_current_entries()}
        if user_input is not None:
            name = user_input["name"].strip()
            port = int(user_input["port"])
            if not slugify(name) or len(name) > 48:
                errors["name"] = "invalid_name"
            elif slugify(name) in names:
                errors["name"] = "duplicate"
            elif not await self._port_ok(port):
                errors["port"] = "port_in_use"
            else:
                self.pairing = {
                    "name": name,
                    "port": port,
                    "token": secrets.token_hex(16),
                    "settings": {
                        key: float(user_input[key]) for key in ("capacite", "densite")
                    },
                }
                return await self.async_step_pair()
        index = 1
        while f"plaato_keg_{index}" in names:
            index += 1
        schema = {
            vol.Required("name", default=f"PLAATO Keg {index}"): str,
            **_port_field(DEFAULT_PORT),
        }
        for key, unit in (("capacite", "L"), ("densite", "kg/L")):
            default, low, high, step = PARAMETERS[key]
            schema[vol.Required(key, default=default)] = _number(low, high, step, unit)
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(schema), errors=errors
        )

    async def async_step_pair(self, user_input=None):
        if user_input is not None:
            if any(
                slugify(e.data["name"]) == slugify(self.pairing["name"])
                for e in self._async_current_entries()
            ):
                return self.async_abort(reason="already_configured")
            return self.async_create_entry(
                title=self.pairing["name"], data=self.pairing
            )
        return self.async_show_form(
            step_id="pair",
            data_schema=vol.Schema({}),
            description_placeholders=await self._endpoint(self.pairing),
        )

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            port = int(user_input["port"])
            if not await self._port_ok(port):
                errors["port"] = "port_in_use"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={"port": port},
                    reload_even_if_entry_is_unchanged=False,
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(_port_field(entry.data["port"])),
            description_placeholders=await self._endpoint(entry.data),
            errors=errors,
        )


class SpeakerOptions(config_entries.OptionsFlow):
    """Keep the pairing and live weighing session when changing the speaker."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            player = user_input.get("lecteur")
            return self.async_create_entry(
                title="", data={"lecteur": player} if player else {}
            )
        schema = vol.Schema(
            {
                vol.Optional("lecteur"): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="media_player")
                )
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, self.config_entry.options
            ),
        )
