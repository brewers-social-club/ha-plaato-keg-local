"""Small allow-listed report. No key, SSID, address, name or raw payloads."""

from __future__ import annotations

import re


async def async_get_config_entry_diagnostics(hass, entry):
    keg = entry.runtime_data
    values = keg.scale.snapshot()
    fw = keg.scale.pins.get(93, "")
    return {
        "tcp_port": entry.data["port"],
        "connexion": values["connexion"],
        "etat": values["etat"],
        "firmware": fw if re.fullmatch(r"[a-zA-Z0-9._-]{1,20}", fw) else None,
        "registres_recus": sorted(keg.scale.pins),
        "lectures_V51_depuis_connexion": keg.count,
        "unite": values["unite"],
        "mesures": {
            key: values[key]
            for key in (
                "lecture",
                "poids",
                "poids_net",
                "volume",
                "niveau",
                "tendance",
                "debit_remplissage",
                "alerte_remplissage",
            )
        },
        "reglages": {
            key: keg.scale.settings[key]
            for key in (
                "capacite",
                "densite",
                "seuil",
                "seuil_alerte",
                "zero",
                "tare",
                "gain",
                "reference",
            )
        },
        "tare_interne_modifiee": keg.scale.offset_changed,
    }
