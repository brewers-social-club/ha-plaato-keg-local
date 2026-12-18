"""Pure Python tests for weighing, the local wire protocol and recorded frames."""

from __future__ import annotations

import asyncio
import struct
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "plaato_keg_local"))
import protocol
from weighing import Scale

KEY = "0" * 31 + "1"  # upstream demonstration token
STAMP = datetime(2026, 12, 18, tzinfo=UTC)


def live(**settings):
    scale = Scale(settings)
    scale.connect(True)
    scale.receive(74, "kg", 0, STAMP)
    return scale


def weigh(scale, value, t=0):
    scale.receive(51, str(value), t, STAMP)
    return scale.snapshot()


class WeighingTest(unittest.TestCase):
    def test_fill_pour_and_settle(self):
        scale = live()
        self.assertEqual(weigh(scale, "-2.770")["etat"], "Régler le zéro")
        scale.capture("zero", 3)
        self.assertEqual(weigh(scale, 1.230, 5)["etat"], "Peser le fût vide")
        scale.capture("fut_vide", 8)
        self.assertAlmostEqual(scale.settings["tare"], 4)
        sample = weigh(scale, 11.330, 9)
        self.assertAlmostEqual(sample["volume"], 10)
        self.assertAlmostEqual(sample["niveau"], 40)
        self.assertEqual(sample["tendance"], "hausse")
        sample = weigh(scale, 10.825, 10)
        self.assertEqual(sample["tendance"], "baisse")
        self.assertAlmostEqual(sample["variation"], -0.5)
        scale.motion.settle(16, scale.net)
        self.assertEqual(scale.snapshot()["tendance"], "stable")
        self.assertAlmostEqual(scale.snapshot()["variation"], -0.5)

    def test_calibration(self):
        scale = live()
        weigh(scale, 0.1)
        scale.capture("zero", 3)
        weigh(scale, 5.2, 4)
        scale.capture("etalonnage", 7)
        self.assertAlmostEqual(scale.gross, 5, places=5)
        self.assertIsNone(scale.net)
        # Second, distinct reference point.
        self.assertAlmostEqual(weigh(scale, 10.3, 10)["poids"], 10, places=5)
        with self.assertRaises(ValueError):
            scale.capture("etalonnage", 15)
        reloaded = live(**scale.settings)
        self.assertAlmostEqual(weigh(reloaded, 10.3)["poids"], 10, places=5)

    def test_no_tare_during_motion_or_if_stale(self):
        scale = live(zero=0)
        weigh(scale, 4.1)
        weigh(scale, 4.3, 1)
        for t in (1, 2.5, 125):
            with self.assertRaises(ValueError):
                scale.capture("fut_vide", t)
        self.assertEqual(scale.settings["tare"], 0)

    def test_noise_and_slow_fill(self):
        scale = live(zero=0, tare=4)
        for t, mass in enumerate((5, 5.01, 4.99, 5.02, 5.03)):
            self.assertEqual(weigh(scale, mass, t)["tendance"], "stable")
        self.assertEqual(weigh(scale, 5.04, 5)["tendance"], "hausse")
        self.assertEqual(weigh(scale, 5.02, 6)["tendance"], "hausse")
        self.assertEqual(weigh(scale, 5.0, 7)["tendance"], "baisse")

    def test_reconnect_removal_and_no_false_pour(self):
        scale = live(zero=0, tare=4)
        weigh(scale, 20)
        sample = weigh(scale, 0, 1)
        self.assertEqual(sample["tendance"], "retire")
        self.assertIsNone(sample["volume"])
        self.assertIsNone(sample["variation"])
        self.assertEqual(weigh(scale, 18, 2)["tendance"], "stable")
        scale.connect(False)
        self.assertIsNone(scale.snapshot()["volume"])
        self.assertEqual(scale.status, "Hors ligne")
        scale.connect(True)
        self.assertIsNone(weigh(scale, 12, 3)["volume"])
        scale.receive(74, "kg", 3.2, STAMP)
        self.assertEqual(scale.snapshot()["tendance"], "stable")

    def test_units_before_and_after_measurement(self):
        scale = Scale({"zero": 0, "tare": 4})
        scale.connect(True)
        self.assertIsNone(weigh(scale, 8)["lecture"])
        scale.receive(71, "1", 1, STAMP)
        scale.receive(75, "2", 1, STAMP)
        self.assertEqual(scale.status, "Passer en kg")
        scale.receive(75, "1", 2, STAMP)
        self.assertIsNone(scale.raw)
        self.assertEqual(weigh(scale, 10, 3)["lecture"], 10)
        scale.receive(71, "2", 4, STAMP)
        self.assertIsNone(weigh(scale, 30, 5)["poids"])
        self.assertEqual(scale.unit, "lb")
        scale.receive(75, "2", 6, STAMP)
        self.assertEqual(scale.unit, "gal")
        self.assertIsNone(scale.snapshot()["volume"])

    def test_stored_scale_tare_changed(self):
        scale = live(zero=0, tare=4, offset_plaato=1.5)
        scale.receive(62, "2.5", 0, STAMP)
        self.assertEqual(weigh(scale, 8)["etat"], "Régler le zéro")
        self.assertIsNone(scale.gross)

    def test_bad_values_and_capacity(self):
        scale = live(zero=0, tare=4, densite=1)
        result = weigh(scale, 30)
        self.assertEqual(result["volume"], 26)
        self.assertEqual(result["niveau"], 100)
        self.assertEqual(result["etat"], "Capacité dépassée")
        for value in ("nan", "inf", "", "1e90", "n/a"):
            self.assertIsNone(weigh(scale, value)["volume"])
            self.assertEqual(scale.status, "Lecture invalide")
        for value in (0, -0.01, float("nan"), 101):
            with self.assertRaises(ValueError):
                scale.set_parameter("densite", value)

    def test_recalculation_is_not_a_pour(self):
        scale = live(zero=0, tare=4)
        weigh(scale, 9)
        weigh(scale, 10, 1)
        scale.set_parameter("densite", 1.0)
        self.assertEqual(scale.snapshot()["volume"], 6)
        self.assertEqual(scale.snapshot()["tendance"], "stable")
        self.assertIsNone(scale.snapshot()["variation"])


class FillingTest(unittest.TestCase):
    def test_irregular_sampling_density_and_stop(self):
        scale = live(zero=0.5, tare=4, densite=1.02, gain=1.01)
        for t in (0, 0.1, 0.3, 0.71, 0.88, 1.5, 2.45, 4.23, 5.8):
            # 100 mL/s = 6 L/min, with nonzero tare, zero and gain.
            raw = 0.5 + (4 + (10 + 0.1 * t) * 1.02) / 1.01
            result = weigh(scale, raw, t)
            self.assertEqual(result["debit_remplissage"], 6 if t >= 0.75 else 0)
        scale.motion.settle(11, scale.net)
        self.assertEqual(scale.snapshot()["debit_remplissage"], 0)

    def test_pause_reversal_and_packet_burst(self):
        scale = live(zero=0, tare=4, densite=1)
        weigh(scale, 4)
        for t in (0.01, 0.01, 0.02, 0.021):
            self.assertEqual(weigh(scale, 4.1 + t, t)["debit_remplissage"], 0)
        self.assertEqual(weigh(scale, 5, 10)["debit_remplissage"], 0)
        self.assertEqual(weigh(scale, 5.2, 11)["debit_remplissage"], 12)
        self.assertEqual(weigh(scale, 5, 12)["debit_remplissage"], 0)
        self.assertEqual(weigh(scale, 5.05, 13)["debit_remplissage"], 3)
        self.assertEqual(weigh(scale, 5.05, 18)["debit_remplissage"], 0)

    def test_single_alert_with_hysteresis(self):
        scale = live(zero=0, tare=4, densite=1.01)
        for t, (litres, active) in enumerate(
            [
                (23.9, False),
                (24, True),
                (24.3, True),
                (23.99, True),
                (24.01, True),
                (23.76, True),
                (23.75, False),
                (24.2, True),
            ]
        ):
            result = weigh(scale, 4 + 1.01 * litres, t * 0.1)
            self.assertEqual(result["alerte_remplissage"], active)
            self.assertEqual(result["debit_remplissage"], 0)

    def test_no_alarm_on_first_sample_or_noise(self):
        scale = live(zero=0, tare=4, densite=1)
        for t, mass in enumerate((28.2, 28.5, 27.9, 28.1, 27.7, 27.99)):
            self.assertFalse(weigh(scale, mass, t)["alerte_remplissage"])
        scale.motion.settle(11, scale.net)
        self.assertFalse(weigh(scale, 28.01, 12)["alerte_remplissage"])
        self.assertTrue(weigh(scale, 28.05, 13)["alerte_remplissage"])

    def test_limits_and_capacity_across_upgrades(self):
        scale = live(capacite=25)
        self.assertEqual(scale.settings["seuil_alerte"], 24)
        scale.set_parameter("capacite", 20)
        self.assertEqual(scale.settings["seuil_alerte"], 19.2)
        for limit in (-0.1, 20.1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                scale.set_parameter("seuil_alerte", limit)
        scale.set_parameter("seuil_alerte", 18.1)
        scale.set_parameter("capacite", 25)
        self.assertEqual(live(**scale.settings).settings["seuil_alerte"], 18.1)
        scale.set_parameter("capacite", 10)
        self.assertEqual(scale.settings["seuil_alerte"], 9.6)
        scale.set_parameter("seuil_alerte", 0)
        scale.set_parameter("capacite", 25)
        self.assertEqual(live(**scale.settings).settings["seuil_alerte"], 0)

    def test_threshold_edits_do_not_trigger_or_interrupt_flow(self):
        scale = live(zero=0, tare=4, densite=1)
        weigh(scale, 27)
        weigh(scale, 27.1, 1)
        scale.set_parameter("seuil_alerte", 23)
        self.assertEqual(scale.snapshot()["debit_remplissage"], 6)
        self.assertFalse(weigh(scale, 27.2, 2)["alerte_remplissage"])
        scale.set_parameter("seuil_alerte", 23.3)
        self.assertTrue(weigh(scale, 27.3, 3)["alerte_remplissage"])
        scale.set_parameter("seuil_alerte", 0)
        self.assertFalse(scale.snapshot()["alerte_remplissage"])
        self.assertFalse(weigh(scale, 28.5, 4)["alerte_remplissage"])

    def test_reading_discontinuities_and_reset(self):
        scale = live(zero=0, tare=4, densite=1)
        for invalid in (0, "nan"):
            weigh(scale, 27, 0)
            self.assertTrue(weigh(scale, 28, 1)["alerte_remplissage"])
            result = weigh(scale, invalid, 2)
            self.assertIsNone(result["debit_remplissage"])
            self.assertIsNone(result["alerte_remplissage"])
            self.assertFalse(weigh(scale, 28.2, 3)["alerte_remplissage"])
            scale.connect(False)
            self.assertIsNone(scale.snapshot()["debit_remplissage"])
            scale.connect(True)
            scale.receive(74, "kg", 0, STAMP)
        weigh(scale, 27.9)
        scale.set_parameter("tare", 3.8)
        self.assertFalse(weigh(scale, 28, 1)["alerte_remplissage"])
        weigh(scale, 27, 2)
        self.assertTrue(weigh(scale, 28, 3)["alerte_remplissage"])
        scale.reset_corrections()
        self.assertFalse(scale.filling.active)
        self.assertIsNone(scale.snapshot()["debit_remplissage"])


def msg(kind, seq, body=b""):
    return struct.pack("!BHH", kind, seq, len(body)) + body


def ack(seq, code=200):
    return struct.pack("!BHH", 0, seq, code)


class Recorder:
    def __init__(self):
        self.scale = Scale({})
        self.data = []
        self.connections = []

    def connection(self, online):
        self.connections.append(online)
        self.scale.connect(online)

    def receive(self, pin, value):
        self.data.append((pin, value))
        self.scale.receive(pin, value, len(self.data) * 0.05, STAMP)


class ProtocolTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = protocol.Listener()
        self.recorder = Recorder()
        self.server.add(KEY, self.recorder)
        await self.server.start(0, "127.0.0.1")
        self.port = self.server.server.sockets[0].getsockname()[1]
        self.addAsyncCleanup(self.server.close)

    async def link(self):
        r, w = await asyncio.open_connection("127.0.0.1", self.port)
        self.addAsyncCleanup(w.wait_closed)
        self.addCleanup(w.close)
        return r, w

    async def test_real_tcp_capture(self):
        stream = (ROOT / "tests/fixtures/keg-2.0.10a.dat").read_bytes()
        chunks = []
        while stream:
            (n,) = struct.unpack("!H", stream[:2])
            chunks.append(stream[2 : 2 + n])
            stream = stream[2 + n :]
        self.assertEqual(len(chunks), 117)
        r, w = await self.link()
        for chunk in chunks:
            w.write(chunk)
            await w.drain()
            await asyncio.sleep(0)
        replies = await asyncio.wait_for(r.readexactly(193 * 5), 3)
        self.assertEqual(replies, b"".join(ack(i) for i in range(1, 194)))
        masses = [float(v) for p, v in self.recorder.data if p == 51]
        self.assertEqual((len(masses), min(masses), max(masses)), (47, -0.01, 7.82))
        self.assertEqual(self.recorder.scale.raw, 0.04)
        self.assertEqual(self.recorder.scale.unit, "kg")
        self.assertEqual(self.recorder.scale.pins[93], "2.0.10a")
        self.assertEqual(self.recorder.scale.status, "Régler le zéro")

    async def test_split_frames_ack_and_ping(self):
        r, w = await self.link()
        for x in msg(17, 7, b"fw\0test") + msg(2, 8, KEY.encode()) + ack(1) + msg(6, 9):
            w.write(bytes([x]))
            await w.drain()
            await asyncio.sleep(0)
        self.assertEqual(
            await asyncio.wait_for(r.readexactly(15), 2), ack(7) + ack(8) + ack(9)
        )

    async def test_wrong_token_and_missing_login(self):
        r, w = await self.link()
        w.write(msg(29, 1, b"x" * 32))
        self.assertEqual(await asyncio.wait_for(r.read(), 2), ack(1, 9))
        r, w = await self.link()
        w.write(msg(20, 1, b"vw\x0051\x0010"))
        self.assertEqual(await asyncio.wait_for(r.read(), 2), b"")
        self.assertEqual(self.recorder.connections, [])
        self.assertEqual(self.recorder.data, [])

    async def test_oversize_and_interrupted_frame(self):
        r, w = await self.link()
        w.write(struct.pack("!BHH", 20, 2, 65535))
        self.assertEqual(await asyncio.wait_for(r.read(), 2), b"")
        r, w = await self.link()
        w.write(msg(29, 1, KEY.encode()) + msg(20, 2, b"vw\x0051\x005.00")[:-3])
        w.write_eof()
        self.assertEqual(await asyncio.wait_for(r.read(), 2), ack(1))
        self.assertEqual(self.recorder.connections, [True, False])
        self.assertEqual(self.recorder.data, [])

    async def test_multi_device_and_replacement(self):
        alt = Recorder()
        unregister = self.server.add("b" * 32, alt)
        r1, w1 = await self.link()
        r2, w2 = await self.link()
        w1.write(msg(29, 1, KEY.encode()) + msg(20, 2, b"vw\x0051\x003.00"))
        w2.write(msg(29, 1, b"b" * 32) + msg(20, 2, b"vw\x0051\x009.00"))
        for r in (r1, r2):
            self.assertEqual(
                await asyncio.wait_for(r.readexactly(10), 2), ack(1) + ack(2)
            )
        self.assertEqual(self.recorder.data, [(51, "3.00")])
        self.assertEqual(alt.data, [(51, "9.00")])
        r3, w3 = await self.link()
        w3.write(msg(29, 7, KEY.encode()))
        self.assertEqual(await asyncio.wait_for(r3.readexactly(5), 2), ack(7))
        self.assertEqual(await asyncio.wait_for(r1.read(), 2), b"")
        self.assertEqual(self.recorder.connections, [True, True])
        unregister()
        self.assertEqual(await asyncio.wait_for(r2.read(), 2), b"")
        self.assertEqual(alt.connections, [True, False])
        self.assertTrue(self.recorder.scale.online)

    async def test_idle_deadline(self):
        with patch.object(protocol, "IDLE_TIMEOUT", 0.08):
            r, w = await self.link()
            w.write(msg(29, 5, KEY.encode()))
            self.assertEqual(await asyncio.wait_for(r.read(), 2), ack(5))
            self.assertEqual(self.recorder.connections, [True, False])


if __name__ == "__main__":
    unittest.main(verbosity=2)
