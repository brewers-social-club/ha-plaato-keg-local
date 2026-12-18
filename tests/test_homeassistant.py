"""Essai de bout en bout avec un vrai Home Assistant Core et un Keg simulé.

Depuis la racine du projet, dans un environnement de test avec Home Assistant
Core 2025.12.5 ou 2026.12.2 installé, lancer « python tests/test_homeassistant.py ».
Avec le paquet home-assistant-frontend, vérifier aussi le chargement de la carte.
La configuration est jetable. Aucune connexion au Home Assistant du local.
"""

import asyncio
import io
import re
import shutil
import socket
import struct
import unittest
import wave
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if find_spec("homeassistant"):
    import aiohttp
    from homeassistant import bootstrap, config_entries, loader
    from homeassistant.config_entries import ConfigEntryState
    from homeassistant.core import HomeAssistant
    from homeassistant.core_config import async_process_ha_core_config
    from homeassistant.helpers.data_entry_flow import FlowManagerIndexView
    from homeassistant.helpers.translation import async_get_translations
    from homeassistant.setup import async_setup_component

DOMAIN = "plaato_keg_local"
PREFIX = "plaato_keg_1_"
HEADER = struct.Struct("!BHH")


def packet(command, seq, *parts):
    """Trame construite indépendamment du décodeur du composant."""
    body = b"\0".join(str(part).encode() for part in parts)
    return HEADER.pack(command, seq, len(body)) + body


@unittest.skipUnless(find_spec("homeassistant"), "Home Assistant Core non installé")
class HomeAssistantTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        path = self.enterClassContext(TemporaryDirectory())
        source = Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN
        shutil.copytree(source, Path(path) / "custom_components" / DOMAIN)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.hass = hass = HomeAssistant(path)
        self.addAsyncCleanup(hass.async_stop, force=True)
        loader.async_setup(hass)
        hass.config.skip_pip = True
        # Charger uniquement le cœur et les services nécessaires au test.
        # Simuler la liste des interfaces réseau dans les conteneurs sans
        # accès à netlink. Les échanges TCP eux-mêmes utilisent de vrais sockets.
        adapter = {
            "name": "lo",
            "index": 1,
            "enabled": True,
            "auto": True,
            "default": True,
            "ipv6": [],
            "ipv4": [{"address": "127.0.0.1", "network_prefix": 8}],
        }
        self.enterContext(
            patch(
                "homeassistant.components.network.network.async_load_adapters",
                return_value=[adapter],
            )
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.http_port = sock.getsockname()[1]
        cfg = {"http": {"server_host": ["127.0.0.1"], "server_port": self.http_port}}
        hass.config_entries = config_entries.ConfigEntries(hass, cfg)
        await loader.async_get_custom_components(hass)
        await bootstrap.async_load_base_functionality(hass)
        for domain in ("homeassistant", "persistent_notification"):
            self.assertTrue(await async_setup_component(hass, domain, cfg))
        await async_process_ha_core_config(
            hass, {"language": "fr", "country": "FR", "time_zone": "Europe/Paris"}
        )
        self.assertTrue(await async_setup_component(hass, "network", cfg))
        self.assertTrue(await async_setup_component(hass, "http", cfg))
        if find_spec("hass_frontend"):
            self.assertTrue(
                await async_setup_component(hass, "frontend", {**cfg, "frontend": {}})
            )
        await hass.async_start()

    async def configure(self, index=1):
        manager = self.hass.config_entries.flow
        view = FlowManagerIndexView(manager)
        first = await manager.async_init(DOMAIN, context={"source": "user"})
        self.assertEqual(first["step_id"], "user")
        # Conversion utilisée par le frontend. Un formulaire valide en Python
        # seul peut encore être impossible à afficher dans Home Assistant.
        form = view._prepare_result_json(first)
        self.assertIsInstance(form["data_schema"], list)
        self.assertTrue(form["data_schema"])
        second = await manager.async_configure(
            first["flow_id"],
            {
                "name": f"PLAATO Keg {index}",
                "port": self.port,
                "capacite": 25.0,
                "densite": 1.01,
            },
        )
        self.assertEqual(second.get("step_id"), "pair", second.get("errors"))
        view._prepare_result_json(second)
        result = await manager.async_configure(second["flow_id"], {})
        self.assertEqual(result["type"], "create_entry")
        entry = result["result"]
        self.assertEqual(entry.state, ConfigEntryState.LOADED)
        self.assertTrue(re.fullmatch(r"[a-f0-9]{32}", entry.data["token"]))
        labels = await async_get_translations(self.hass, "fr", "config", [DOMAIN])
        description = labels[f"component.{DOMAIN}.config.step.pair.description"]
        rendered = description.format(**second["description_placeholders"])
        self.assertIn(entry.data["token"], rendered)
        self.assertIn(str(self.port), rendered)
        return entry

    async def expect(self, key, expected, platform="sensor", timeout=2.5):
        """Accepter un court délai de publication et le regroupement des trames."""
        entity_id = f"{platform}.{PREFIX}{key}"
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            state = self.hass.states.get(entity_id)
            if state is not None:
                if isinstance(expected, str):
                    if state.state == expected:
                        return
                elif (
                    state.state not in ("unknown", "unavailable")
                    and abs(float(state.state) - expected) < 0.00051
                ):
                    return
            if asyncio.get_running_loop().time() >= deadline:
                states = {
                    item.entity_id: item.state
                    for item in self.hass.states.async_all()
                    if "plaato" in item.entity_id
                }
                self.fail(f"{entity_id} attendu {expected!r}, états obtenus {states}")
            await asyncio.sleep(0.03)

    async def login(self, token):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        self.addAsyncCleanup(writer.wait_closed)
        self.addCleanup(writer.close)
        writer.write(packet(29, 1, token))
        await writer.drain()
        reply = await asyncio.wait_for(reader.readexactly(HEADER.size), timeout=2)
        self.assertEqual(HEADER.unpack(reply), (0, 1, 200))
        return reader, writer

    async def check_mode_kg(self, token):
        """Un message en litres ne doit pas devenir une masse en kilogrammes."""
        reader, writer = await self.login(token)
        writer.write(
            packet(20, 2, "vw", 51, "13.1")
            + packet(20, 3, "vw", 71, 1)
            + packet(20, 4, "vw", 74, "litre")
            + packet(20, 5, "vw", 75, 2)
        )
        await writer.drain()
        await self.expect("etat", "Passer en kg")
        for key in ("lecture", "poids", "volume"):
            state = self.hass.states.get(f"sensor.{PREFIX}{key}")
            self.assertIn(state.state, ("unavailable", "unknown"))
        # Écarter les accusés de réception avant d'inspecter les commandes.
        for seq in range(2, 6):
            frame = await asyncio.wait_for(reader.readexactly(HEADER.size), 2)
            self.assertEqual(HEADER.unpack(frame), (0, seq, 200))
        await self.hass.services.async_call(
            "button",
            "press",
            {"entity_id": f"button.{PREFIX}mode_kg"},
            blocking=True,
        )
        for pin in (71, 75):
            frame = await asyncio.wait_for(reader.readexactly(HEADER.size), 2)
            command, _, size = HEADER.unpack(frame)
            self.assertEqual(command, 20)
            body = await asyncio.wait_for(reader.readexactly(size), 2)
            self.assertEqual(body.split(b"\0"), [b"vw", str(pin).encode(), b"1"])
        await self.expect("connexion", "off", "binary_sensor")

    async def connect(self, token, value):
        _, writer = await self.login(token)
        # Au démarrage, le Keg peut envoyer V51 avant les indicateurs d’unité.
        writer.write(
            packet(20, 2, "vw", 51, value)
            + packet(20, 3, "vw", 71, 1)
            + packet(20, 4, "vw", 74, "kg")
            + packet(20, 5, "vw", 75, 1)
        )
        await writer.drain()
        await self.expect("connexion", "on", "binary_sensor")
        await self.expect("lecture", float(value))
        return writer

    async def press(self, button):
        if button in ("zero", "fut_vide"):
            await asyncio.sleep(3.1)
        await self.hass.services.async_call(
            "button",
            "press",
            {"entity_id": f"button.{PREFIX}{button}"},
            blocking=True,
        )

    async def test_config_pesee_deconnexion_et_rechargement(self):
        """Tester la chaîne complète, puis relire les réglages après rechargement."""
        entry = await self.configure()
        await self.expect("connexion", "off", "binary_sensor")
        await self.expect("capacite", 25, "number")
        await self.expect("densite", 1.010, "number")
        await self.check_mode_kg(entry.data["token"])
        writer = await self.connect(entry.data["token"], "0.040")
        await self.press("zero")
        await self.expect("poids", 0)
        writer.write(packet(20, 6, "vw", 51, "4.040"))
        await writer.drain()
        await self.expect("poids", 4)
        await self.press("fut_vide")
        await self.expect("tare", 4, "number")
        await self.expect("volume", 0)
        writer.write(packet(20, 7, "vw", 51, "14.140"))
        await writer.drain()
        await self.expect("volume", 10)
        await self.expect("niveau", 40)
        from custom_components.plaato_keg_local.diagnostics import (
            async_get_config_entry_diagnostics,
        )

        report = await async_get_config_entry_diagnostics(self.hass, entry)
        self.assertNotIn(entry.data["token"], str(report))
        self.assertEqual(report["lectures_V51_depuis_connexion"], 3)
        self.assertAlmostEqual(report["mesures"]["volume"], 10)
        await self.expect("poids_net", 10.1)
        await self.expect("tendance", "hausse")
        writer.write(packet(20, 8, "vw", 51, "13.635"))
        await writer.drain()
        await self.expect("volume", 9.5)
        await self.expect("niveau", 38)
        await self.expect("tendance", "baisse")
        await self.expect("debit_remplissage", 0)
        await self.expect("variation", -0.5)
        await self.expect("tendance", "stable", timeout=6.5)
        await self.expect("debit_remplissage", 0)
        await self.expect("variation", -0.5)
        writer.close()
        await writer.wait_closed()
        await self.expect("connexion", "off", "binary_sensor")
        await self.expect("etat", "Hors ligne")
        await self.hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": f"number.{PREFIX}capacite", "value": 20.0},
            blocking=True,
        )
        await self.expect("capacite", 20, "number")
        await self.expect("seuil_alerte", 19.2, "number")
        limit = self.hass.states.get(f"number.{PREFIX}seuil_alerte")
        self.assertEqual(limit.attributes["max"], 20)
        self.assertTrue(await self.hass.config_entries.async_reload(entry.entry_id))
        await self.expect("tare", 4, "number")
        await self.expect("capacite", 20, "number")
        await self.connect(entry.data["token"], "13.635")
        await self.expect("volume", 9.5)
        await self.expect("niveau", 47.5)
        self.assertTrue(await self.hass.config_entries.async_unload(entry.entry_id))

    async def test_debit_alerte_et_lecteur(self):
        """Vérifier le débit et une seule lecture du son par franchissement."""
        hass = self.hass
        entry = await self.configure()
        player = "media_player.test"
        sounds = []
        hass.config.internal_url = f"http://127.0.0.1:{self.http_port}"
        hass.states.async_set(player, "idle")

        async def play_media(call):
            sounds.append(call.data)

        hass.services.async_register("media_player", "play_media", play_media)

        async def threshold(litres):
            await hass.services.async_call(
                "number",
                "set_value",
                {"entity_id": f"number.{PREFIX}seuil_alerte", "value": litres},
                blocking=True,
            )
            await self.expect("seuil_alerte", litres, "number")

        await self.expect("seuil_alerte", 24, "number")
        limit = hass.states.get(f"number.{PREFIX}seuil_alerte")
        self.assertEqual(limit.attributes["unit_of_measurement"], "L")
        self.assertEqual(limit.attributes["max"], 25)
        await threshold(20)
        options = hass.config_entries.options
        form = await options.async_init(entry.entry_id)
        self.assertEqual(form["step_id"], "init")
        fields = FlowManagerIndexView(options)._prepare_result_json(form)["data_schema"]
        self.assertEqual(fields[0]["name"], "lecteur")
        saved = await options.async_configure(form["flow_id"], {"lecteur": player})
        self.assertEqual(saved["type"], "create_entry")
        self.assertEqual(entry.options.get("lecteur"), player)
        # Le scénario précédent vérifie le zéro et la tare par les boutons.
        # Reproduire ici une balance déjà étalonnée avec un fût vide de 4 kg.
        settings = {**entry.data["settings"], "zero": 0.0, "tare": 4.0}
        hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, "settings": settings},
        )
        await hass.async_block_till_done()
        self.assertTrue(await hass.config_entries.async_reload(entry.entry_id))
        await self.expect("seuil_alerte", 20, "number")
        self.assertEqual(entry.options.get("lecteur"), player)

        def kg(litres):
            return f"{4 + 1.01 * litres:.3f}"

        writer = await self.connect(entry.data["token"], kg(19))
        await self.expect("volume", 19)
        await self.expect("alerte_remplissage", "off", "binary_sensor")
        await self.press("tester_alerte")
        await hass.async_block_till_done()
        self.assertEqual(len(sounds), 1)
        sound = sounds.pop()
        self.assertIn(sound["entity_id"], (player, [player]))
        self.assertEqual(sound["media_content_type"], "music")
        url = f"{hass.config.internal_url}/{DOMAIN}/alerte.wav"
        self.assertEqual(sound["media_content_id"], url)
        async with aiohttp.ClientSession() as session, session.get(url) as response:
            self.assertEqual(response.status, 200)
            with wave.open(io.BytesIO(await response.read()), "rb") as wav:
                self.assertGreater(wav.getnframes(), 0)

        async def sample(seq, litres):
            writer.write(packet(20, seq, "vw", 51, kg(litres)))
            await writer.drain()
            await self.expect("volume", litres)
            await hass.async_block_till_done()

        for seq, litres in enumerate((19.2, 19.4, 19.6, 19.8), 6):
            await asyncio.sleep(0.25)
            await sample(seq, litres)
        await self.expect("tendance", "hausse")
        rate = hass.states.get(f"sensor.{PREFIX}debit_remplissage")
        self.assertEqual(rate.attributes["unit_of_measurement"], "L/min")
        self.assertGreater(float(rate.state), 0)
        self.assertEqual(sounds, [])
        await sample(10, 20.1)
        await self.expect("alerte_remplissage", "on", "binary_sensor")
        self.assertEqual(sounds, [sound])
        # Une hausse supplémentaire et une légère oscillation ne doivent pas
        # redéclencher le son. Au moins 0,25 L sous le seuil réarment l'alerte.
        await sample(11, 20.2)
        await self.expect("tendance", "stable", timeout=6.5)
        await self.expect("debit_remplissage", 0)
        await sample(12, 19.9)
        await self.expect("debit_remplissage", 0)
        await self.expect("alerte_remplissage", "on", "binary_sensor")
        await sample(13, 20.1)
        self.assertEqual(sounds, [sound])
        await sample(14, 19.6)
        await self.expect("alerte_remplissage", "off", "binary_sensor")
        await sample(15, 20.2)
        await self.expect("alerte_remplissage", "on", "binary_sensor")
        self.assertEqual(sounds, [sound, sound])
        await threshold(21)
        await self.expect("alerte_remplissage", "off", "binary_sensor")
        writer.close()
        await writer.wait_closed()
        await self.expect("connexion", "off", "binary_sensor")
        # La charge dépasse le nouveau seuil lors de la reconnexion.
        writer = await self.connect(entry.data["token"], kg(21.3))
        await self.expect("volume", 21.3)
        await hass.async_block_till_done()
        self.assertEqual(sounds, [sound, sound])
        await threshold(0)
        await self.expect("alerte_remplissage", "off", "binary_sensor")
        await sample(6, 19)
        await sample(7, 22)
        await self.expect("alerte_remplissage", "off", "binary_sensor")
        self.assertEqual(sounds, [sound, sound])
        form = await options.async_init(entry.entry_id)
        await options.async_configure(form["flow_id"], {})
        self.assertNotIn("lecteur", entry.options)
        await self.expect("connexion", "on", "binary_sensor")
        self.assertTrue(await hass.config_entries.async_unload(entry.entry_id))

    async def test_carte_multi_et_port(self):
        """Deux balances, reconfiguration du port et service HTTP facultatif."""
        entry = await self.configure()
        if find_spec("hass_frontend"):
            from homeassistant.components import frontend

            urls = list(self.hass.data[frontend.DATA_EXTRA_MODULE_URL].urls)
            url = next(u for u in urls if "plaato-keg-local.js" in u)
            async with (
                aiohttp.ClientSession() as session,
                session.get(f"http://127.0.0.1:{self.http_port}{url}") as response,
            ):
                self.assertEqual(response.status, 200)
                self.assertIn(b"plaato-keg-local", await response.read())
        second = await self.configure(2)
        self.assertNotEqual(second.data["token"], entry.data["token"])
        self.assertEqual(second.data["port"], entry.data["port"])
        first_writer = await self.connect(entry.data["token"], "4.200")
        _, writer = await self.login(second.data["token"])
        writer.write(
            packet(20, 2, "vw", 51, "6.200")
            + packet(20, 3, "vw", 71, 1)
            + packet(20, 4, "vw", 74, "kg")
            + packet(20, 5, "vw", 75, 1)
        )
        await writer.drain()
        await asyncio.sleep(0.35)
        self.assertEqual(
            float(self.hass.states.get("sensor.plaato_keg_2_lecture").state), 6.2
        )
        await self.expect("lecture", 4.2)
        self.assertTrue(await self.hass.config_entries.async_unload(second.entry_id))
        first_writer.write(packet(20, 6, "vw", 51, "7.800"))
        await first_writer.drain()
        await self.expect("lecture", 7.8)
        m = self.hass.config_entries.flow
        flow = await m.async_init(
            DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
        )
        self.assertEqual(flow["step_id"], "reconfigure")
        self.assertEqual(flow["description_placeholders"]["token"], entry.data["token"])
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            new_port = sock.getsockname()[1]
        result = await m.async_configure(flow["flow_id"], {"port": new_port})
        self.assertEqual(result["reason"], "reconfigure_successful")
        self.port = new_port
        await self.hass.async_block_till_done()
        await self.connect(entry.data["token"], "3.900")
        await self.expect("lecture", 3.9)
        self.assertTrue(await self.hass.config_entries.async_unload(entry.entry_id))


if __name__ == "__main__":
    unittest.main(verbosity=2)
