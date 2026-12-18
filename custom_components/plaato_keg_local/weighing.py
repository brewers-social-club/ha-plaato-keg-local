"""Pure weighing and movement logic. All computations use kg, litres and seconds."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from datetime import datetime

STABLE_AFTER = 5.0
CALM_TIME = 2.0
MAX_ZERO_AGE = 120.0
RATE_WINDOW = 4.0
MIN_RATE_INTERVAL = 0.75
ALERT_HYSTERESIS = 0.25

# key: initial value, minimum, maximum, increment
PARAMETERS = {
    "capacite": (25.0, 0.1, 100.0, 0.1),
    "densite": (1.010, 0.8, 1.4, 0.0001),
    "tare": (0.0, 0.0, 60.0, 0.001),
    "seuil": (40.0, 10.0, 2000.0, 10.0),
    "seuil_alerte": (24.0, 0.0, 100.0, 0.1),
    "reference": (5.0, 1.0, 50.0, 0.01),
}
DEFAULTS = {k: v[0] for k, v in PARAMETERS.items()} | {
    "zero": None,
    "gain": 1.0,
    "offset_plaato": None,
}


def numeric(value: str) -> float | None:
    try:
        v = float(value)
    except (ValueError, TypeError):
        return None
    return v if math.isfinite(v) else None


@dataclass
class Motion:
    """Track cumulative changes, including slow fills and direction reversals."""

    anchor: float | None = None
    extreme: float | None = None
    direction: int = 0
    delta: float | None = None
    until: float | None = None

    def settle(self, now: float, mass: float | None) -> None:
        if self.until is not None and now >= self.until:
            self.anchor = self.extreme = mass
            self.until = None
            self.direction = 0

    def feed(self, mass: float, now: float, threshold: float) -> None:
        if self.anchor is None:
            self.anchor = self.extreme = mass
            return
        if not self.direction:
            if abs(mass - self.anchor) + 1e-9 < threshold:
                return
            self.direction = 1 if mass > self.anchor else -1
            self.extreme = mass
            self.until = now + STABLE_AFTER
        else:
            progress = (mass - self.extreme) * self.direction
            if progress <= -threshold + 1e-9:
                self.direction *= -1
                self.anchor = self.extreme
                self.extreme = mass
                self.until = now + STABLE_AFTER
            elif progress > 1e-8:
                self.extreme = mass
                self.until = now + STABLE_AFTER
        self.delta = mass - self.anchor


def default_alert(capacity: float) -> float:
    """Reserve 4% headroom by default, i.e. 1 L for a 25 L keg."""
    return min(capacity, max(0.1, round(0.96 * capacity, 1)))


class Filling:
    """Estimate positive flow and latch an upward crossing independently of the UI."""

    def __init__(self) -> None:
        self.samples: deque[tuple[float, float]] = deque(maxlen=128)
        self.rate = 0.0
        self.reset_alert(None, 0)

    def reset_alert(self, litres: float | None, limit: float) -> None:
        self.active = False
        self.armed = litres is not None and 0 < limit and litres < limit - 1e-8
        self.initialized = litres is not None

    def feed(self, now: float, litres: float, direction: int, limit: float) -> None:
        # A first sample above the limit or a changed setting is not a crossing.
        if not self.initialized or not limit:
            self.reset_alert(litres, limit)
        elif litres <= max(0, limit - ALERT_HYSTERESIS) + 1e-8:
            self.armed = True
            self.active = False
        elif self.armed and direction > 0 and litres + 1e-8 >= limit:
            self.active = True
            self.armed = False

        # Regress volume against monotonic receipt times. This avoids spikes from
        # uneven Wi-Fi delivery and keeps a stationary or draining keg at zero.
        points = self.samples
        self.rate = 0.0
        if direction < 0:
            points.clear()
        while points and now - points[0][0] > RATE_WINDOW:
            points.popleft()
        if points and now - points[-1][0] < 0.02:
            points.pop()
        points.append((now, litres))
        if direction <= 0 or now - points[0][0] < MIN_RATE_INTERVAL:
            return
        start = points[0][0]
        mean_t = sum(t - start for t, _ in points) / len(points)
        mean_l = sum(v for _, v in points) / len(points)
        cov = sum((t - start - mean_t) * (v - mean_l) for t, v in points)
        var = sum((t - start - mean_t) ** 2 for t, _ in points)
        self.rate = round(max(0.0, 60 * cov / var), 2)


class Scale:
    """Keep the original V51 reading separate from corrected mass and liquid."""

    def __init__(self, settings: dict) -> None:
        self.settings = DEFAULTS | settings
        if "seuil_alerte" not in settings:
            self.settings["seuil_alerte"] = default_alert(self.settings["capacite"])
        self.last_at: datetime | None = None
        self.connect(False)

    def connect(self, online: bool) -> None:
        self.online = online
        self.pins: dict[int, str] = {}
        self.filling = Filling()
        self.motion = Motion()
        self.pending = None
        self.raw = None
        self.raw_time = None
        self.quiet_since = None
        self.quiet_base = None
        self.bad_sample = False

    @property
    def unit(self) -> str | None:
        system = self.pins.get(71)
        mode = self.pins.get(75)
        label = self.pins.get(74, "").strip().lower()
        if system in ("1", "2") and mode in ("1", "2"):
            return {
                ("1", "1"): "kg",
                ("1", "2"): "L",
                ("2", "1"): "lb",
                ("2", "2"): "gal",
            }[system, mode]
        if mode == "2" or system == "2":
            return "autre"
        if label in ("kg", "kgs", "kilogram", "kilograms"):
            return "kg"
        if label in ("l", "litre", "liter", "litres", "liters"):
            return "L"
        if label in ("lb", "lbs", "pounds"):
            return "lb"
        if label in ("gal", "gallon", "gallons"):
            return "gal"
        return "autre" if label else None

    @property
    def offset_changed(self) -> bool:
        stored = self.settings["offset_plaato"]
        current = numeric(self.pins.get(62, ""))
        return (
            stored is not None
            and current is not None
            and abs(current - stored) > 0.0005
        )

    @property
    def gross(self) -> float | None:
        zero = self.settings["zero"]
        if self.raw is None or zero is None or self.offset_changed:
            return None
        return (self.raw - zero) * self.settings["gain"]

    @property
    def removed(self) -> bool:
        tare = self.settings["tare"]
        gross = self.gross
        return bool(
            tare
            and gross is not None
            and gross < tare - min(tare / 2, max(0.15, tare * 0.05))
        )

    @property
    def net(self) -> float | None:
        tare = self.settings["tare"]
        gross = self.gross
        if not tare or gross is None or self.removed:
            return None
        return max(0.0, gross - tare)

    @property
    def status(self) -> str:
        if not self.online:
            return "Hors ligne"
        if self.unit is None:
            return "Unité inconnue"
        if self.unit != "kg":
            return "Passer en kg"
        if self.bad_sample:
            return "Lecture invalide"
        if self.raw is None:
            return "En attente de pesée"
        if self.settings["zero"] is None or self.offset_changed:
            return "Régler le zéro"
        if not self.settings["tare"]:
            return "Peser le fût vide"
        if self.removed:
            return "Fût retiré"
        if self.net / self.settings["densite"] > self.settings["capacite"] * 1.01:
            return "Capacité dépassée"
        return "Prêt"

    def snapshot(self) -> dict:
        rho = self.settings["densite"]
        liquid = self.net
        litres = None if liquid is None else liquid / rho
        tendency = "attente"
        if self.removed:
            tendency = "retire"
        elif liquid is not None:
            tendency = {-1: "baisse", 0: "stable", 1: "hausse"}[self.motion.direction]
        return {
            "etat": self.status,
            "tendance": tendency,
            "derniere_pesee": self.last_at,
            "lecture": self.raw,
            "poids": self.gross,
            "poids_net": liquid,
            "volume": litres,
            "debit_remplissage": None
            if litres is None
            else (self.filling.rate if self.motion.direction > 0 else 0.0),
            "alerte_remplissage": self.filling.active if litres is not None else None,
            "niveau": None
            if litres is None
            else min(100.0, 100 * litres / self.settings["capacite"]),
            "variation": None if self.motion.delta is None else self.motion.delta / rho,
            "coefficient": self.settings["gain"],
            "decalage": self.settings["zero"],
            "unite": self.unit,
            "connexion": self.online,
        }

    def _forget(self) -> None:
        self.filling = Filling()
        self.raw = self.raw_time = self.pending = self.quiet_since = self.quiet_base = (
            None
        )
        self.motion = Motion()

    def _accept(self, value: float, now: float, stamp: datetime) -> None:
        self.motion.settle(now, self.net)
        self.raw = value
        self.raw_time = now
        self.last_at = stamp
        if self.quiet_base is None or abs(value - self.quiet_base) > 0.020001:
            self.quiet_since = now
            self.quiet_base = value
        if self.net is None:
            self.motion = Motion()
            self.filling = Filling()
        else:
            self.motion.feed(self.net, now, self.settings["seuil"] / 1000)
            self.filling.feed(
                now,
                self.net / self.settings["densite"],
                self.motion.direction,
                self.settings["seuil_alerte"],
            )

    def receive(self, pin: int, value: str, now: float, stamp: datetime) -> bool:
        if not self.online or pin not in (51, 62, 71, 74, 75, 93):
            return False
        previous = self.unit
        if pin == 51:
            v = numeric(value)
            self.bad_sample = v is None or not -100 <= v <= 100
            if self.bad_sample:
                self._forget()
            elif previous == "kg":
                self._accept(v, now, stamp)
            elif previous is None:
                # The stock firmware often announces V51 before its unit.
                self.pending = (v, now, stamp)
            return True
        if pin == 62 and numeric(value) is None:
            return False
        old_offset = self.pins.get(62)
        self.pins[pin] = value
        if (
            pin == 62
            and old_offset is not None
            and numeric(old_offset) != numeric(value)
        ):
            self._forget()
        if previous != self.unit:
            if self.unit == "kg" and previous is None and self.pending:
                if now - self.pending[1] <= 15:
                    self._accept(*self.pending)
                self.pending = None
            else:
                self._forget()
        return True

    def _reset_motion(self) -> None:
        self.motion = Motion(anchor=self.net, extreme=self.net)
        self.filling = Filling()
        self._reset_alert()

    def _reset_alert(self) -> None:
        litres = None if self.net is None else self.net / self.settings["densite"]
        self.filling.reset_alert(litres, self.settings["seuil_alerte"])

    def reset_corrections(self) -> None:
        self.settings.update(gain=1.0, zero=None, tare=0.0, offset_plaato=None)
        self._reset_motion()

    def set_parameter(self, key: str, value: float) -> None:
        _, lower, upper, _ = PARAMETERS[key]
        if not math.isfinite(value) or not lower <= value <= upper:
            raise ValueError("Valeur hors limites.")
        if key == "seuil_alerte":
            if value > self.settings["capacite"] + 1e-8:
                raise ValueError("Le seuil dépasse la capacité du fût.")
            value = round(value, 1)
        if value == self.settings[key]:
            return
        if key == "capacite":
            limit = self.settings["seuil_alerte"]
            if limit > value or limit == default_alert(self.settings["capacite"]):
                self.settings["seuil_alerte"] = default_alert(value)
        if (
            key == "tare"
            and value
            and (self.settings["zero"] is None or self.offset_changed)
        ):
            raise ValueError("Fais d’abord le zéro, plateau vide.")
        self.settings[key] = value
        if key in ("tare", "densite", "seuil"):
            self._reset_motion()
        elif key in ("seuil_alerte", "capacite"):
            self._reset_alert()

    def capture(self, action: str, now: float) -> None:
        if self.raw is None or self.unit != "kg" or not self.online:
            raise ValueError("Attends une lecture de la balance en kg.")
        if now - self.raw_time > MAX_ZERO_AGE:
            raise ValueError(
                "Pesée trop ancienne. Repose la charge ou reconnecte la balance et attends une nouvelle lecture."
            )
        if now - self.quiet_since < CALM_TIME:
            raise ValueError("Laisse la charge se stabiliser au moins deux secondes.")
        if action == "zero":
            self.settings.update(
                zero=self.raw, tare=0.0, offset_plaato=numeric(self.pins.get(62, ""))
            )
        elif self.gross is None:
            raise ValueError("Fais d’abord le zéro, plateau vide.")
        elif action == "fut_vide":
            if not 0.05 <= self.gross <= 60:
                raise ValueError("Pose un fût vide sur le plateau et vérifie le zéro.")
            self.settings["tare"] = round(self.gross, 3)
        elif action == "etalonnage":
            span = self.raw - self.settings["zero"]
            gain = self.settings["reference"] / span if span > 0 else 0
            if not 0.8 <= gain <= 1.2:
                raise ValueError(
                    "Écart trop grand. Vérifie le zéro, le poids de référence et les unités."
                )
            self.settings.update(gain=round(gain, 7), tare=0.0)
        else:
            raise ValueError("Action inconnue.")
        self._reset_motion()
