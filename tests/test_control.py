"""Tests der Steuerung (hems_bridge.py): Lebenszeichen, Befehlsfolge, Betriebsart im Watt-Weg.

Umrechnung mit den Spannungen aus `make_state` (230/231/229 V): 6900 W = 10 A dreiphasig,
2300 W = 10 A einphasig. Der Ampere-Weg entfällt (D-009).
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

import custom_components.wallbox_provider.heartbeat as heartbeat_module
from custom_components.wallbox_provider.const import (
    CONF_KEEPALIVE,
    PHASE_MODE_FIXED_3,
)
from tests.conftest import (
    STATUS_ENTITY,
    WATT_ENTITY,
    entity_ids_by_key,
    hems_zyklus,
    set_budget,
    setup_entry,
)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    now = [1000.0]

    class _FakeTime:
        @staticmethod
        def monotonic() -> float:
            return now[0]

    monkeypatch.setattr(heartbeat_module, "time", _FakeTime)
    return now


async def _tick(hass: HomeAssistant, seconds: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


def _control(entry):
    return entry.runtime_data.control


# ---- Start und Lebenszeichen ----


async def test_start_ohne_lebenszeichen_stoppt(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    assert adapter.calls == [("allow", False)]
    assert _control(entry).status == "kein_hems_lebenszeichen"
    assert _control(entry).control_path == "hems_watt"  # Eintrag ohne Befehlsweg (vor D-009)


async def test_alter_positiver_sollwert_beim_start_startet_nicht(
    hass: HomeAssistant, monkeypatch
) -> None:
    hass.states.async_set(WATT_ENTITY, "6900")
    hass.states.async_set(STATUS_ENTITY, "", {
        "zyklus_zaehler": 57, "zyklus_intervall_s": 30, "ladevertrag_version": 1,
        "ladeziele": {"wallbox": {"anbindung": "wallbox_provider", "leistung_w": 6900,
                                  "zuordnung_id": "vom-letzten-prozess"}}})
    entry, adapter = await setup_entry(hass, monkeypatch)
    assert adapter.calls == [("allow", False)]

    adapter.calls.clear()
    await hems_zyklus(hass)  # frisch, aber Bestätigung gilt einer alten Zuordnung
    assert ("allow", True) not in adapter.calls
    assert _control(entry).status == "keine_bestaetigung"

    await set_budget(hass, entry, 6900)
    assert adapter.calls[-3:] == [("phases", 3), ("current", 10), ("allow", True)]
    assert _control(entry).status == "hems"


async def test_hems_budget_wird_umgesetzt(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    adapter.calls.clear()

    await set_budget(hass, entry, 6900)
    assert adapter.calls[-3:] == [("phases", 3), ("current", 10), ("allow", True)]
    assert _control(entry).last_hems_current_a == 10
    assert _control(entry).last_hems_phases == 3


async def test_phasenmodus_nur_bei_aenderung(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    await set_budget(hass, entry, 8280)
    assert ("current", 12) in adapter.calls
    assert ("allow", False) not in adapter.calls  # kein Zwischenstopp
    assert ("phases", 3) not in adapter.calls


async def test_zwischenstand_stoppt_nicht(hass: HomeAssistant, monkeypatch) -> None:
    """HEMS schreibt erst den Helfer, dann den Commit: der Helfer gilt (Pflicht 4, 08.12.2026)."""
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    hass.states.async_set(WATT_ENTITY, "4140")  # Runterregeln, Commit noch auf 6900
    await hass.async_block_till_done()
    assert adapter.calls[0] == ("current", 6)
    assert ("allow", False) not in adapter.calls
    assert _control(entry).status == "hems"
    await set_budget(hass, entry, 6900)  # Hochregeln
    assert ("allow", False) not in adapter.calls
    assert adapter.calls[-2:] == [("current", 10), ("allow", True)]


async def test_commit_null_stoppt_sofort(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    await set_budget(hass, entry, 6900, 0.0)
    assert adapter.calls[-1] == ("allow", False)
    assert ("allow", True) not in adapter.calls


async def test_null_nimmt_freigabe_zurueck(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    hass.states.async_set(WATT_ENTITY, "0")  # Null im Helfer gilt sofort
    await hass.async_block_till_done()
    assert adapter.calls == [("allow", False)]


@pytest.mark.parametrize(
    ("watt", "confirmed", "status"),
    [("-6", -6.0, "ungueltiger_sollwert"), ("abc", 0.0, "ungueltiger_sollwert"),
     ("unavailable", 0.0, "ungueltiger_sollwert")],
)
async def test_ungueltiges_budget_stoppt(
    hass: HomeAssistant, monkeypatch, watt: str, confirmed: float, status: str
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 2300)
    adapter.calls.clear()

    await set_budget(hass, entry, watt, confirmed)
    assert adapter.calls[-1] == ("allow", False)
    assert ("allow", True) not in adapter.calls
    assert _control(entry).status == status


async def test_ausbleibendes_lebenszeichen_stoppt_und_kommt_zurueck(
    hass: HomeAssistant, monkeypatch, clock
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    clock[0] += 91  # Frist 3 × 30 s
    await _tick(hass, 5)
    assert adapter.calls == [("allow", False)]
    assert _control(entry).status == "kein_hems_lebenszeichen"
    assert _control(entry).last_hems_current_a == 0

    adapter.calls.clear()
    await hems_zyklus(hass)
    assert adapter.calls == [("current", 10), ("allow", True)]


# ---- Neuschreiben, Fehler, Wiederholung ----


async def test_sollwert_wird_regelmaessig_neu_geschrieben(
    hass: HomeAssistant, monkeypatch
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch, options={CONF_KEEPALIVE: 30})
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    await _tick(hass, 31)
    assert adapter.calls == [("current", 10), ("allow", True)]


async def test_schreibfehler_bleibt_sichtbar_und_wird_wiederholt(
    hass: HomeAssistant, monkeypatch
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    adapter.fail_writes = True
    await set_budget(hass, entry, 6900)
    control = _control(entry)
    assert control.status == "schreibfehler"
    assert control.last_hems_current_a is None
    ids = entity_ids_by_key(hass, entry)
    assert hass.states.get(ids["hems_soll_ladestrom"]).state == "unavailable"

    adapter.fail_writes = False
    adapter.calls.clear()
    await _tick(hass, 31)
    # Phasenmodus war nie erfolgreich geschrieben → wird mit wiederholt.
    assert adapter.calls == [("phases", 3), ("current", 10), ("allow", True)]
    assert control.status == "hems"
    assert hass.states.get(ids["hems_soll_ladestrom"]).state == "10"


async def test_stopp_ueberholt_laufende_positive_folge(hass: HomeAssistant, monkeypatch) -> None:
    """Kommt während des Phasenschritts ein Stopp, entfallen Strom und Freigabe ein."""
    entry, adapter = await setup_entry(hass, monkeypatch)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 2300)  # einphasig 10 A
    adapter.calls.clear()

    async def stopp_waehrend_phasenwechsel(kind, value):
        if kind == "phases":
            hass.states.async_set(WATT_ENTITY, "0")

    adapter.on_write = stopp_waehrend_phasenwechsel
    await set_budget(hass, entry, 6900)  # Hochschalten auf drei Phasen

    after = adapter.calls[adapter.calls.index(("phases", 3)):]
    assert ("current", 10) not in after
    assert ("allow", True) not in after
    assert adapter.calls[-1] == ("allow", False)


# ---- Phasenbetrieb ----


async def test_feste_phasenzahl_schreibt_nie_den_phasenmodus(
    hass: HomeAssistant, monkeypatch
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch, phase_mode=PHASE_MODE_FIXED_3)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    assert ("phases", 3) not in adapter.calls
    assert adapter.calls[-2:] == [("current", 10), ("allow", True)]
    ids = entity_ids_by_key(hass, entry)
    assert "hems_soll_phasenanzahl" not in ids
    assert "manuelle_phasenanzahl" not in ids


# ---- Betriebsart manuell ----


async def test_manuell_ignoriert_hems_und_nutzt_manuelle_werte(
    hass: HomeAssistant, monkeypatch
) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch)
    ids = entity_ids_by_key(hass, entry)
    await hems_zyklus(hass)
    await set_budget(hass, entry, 6900)
    adapter.calls.clear()

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": ids["hems_steuerung_aktiv"]}, blocking=True
    )
    assert adapter.calls == [("allow", False)]  # manueller Standard 0 A
    assert _control(entry).status == "manuell"

    adapter.calls.clear()
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": ids["manuelle_phasenanzahl"], "option": "1"}, blocking=True,
    )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": ids["manueller_ladestrom"], "value": 8},
        blocking=True,
    )
    assert adapter.calls[-3:] == [("phases", 1), ("current", 8), ("allow", True)]

    adapter.calls.clear()
    hass.states.async_set(WATT_ENTITY, "11040")
    await hass.async_block_till_done()
    assert adapter.calls == []  # HEMS-Helfer wirkt im manuellen Betrieb nicht

    adapter.calls.clear()
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": ids["hems_steuerung_aktiv"]}, blocking=True
    )
    # Wechsel des Befehlsgebers: neue Zuordnung, das alte Budget gilt nicht mehr.
    assert adapter.calls == [("allow", False)]
    await set_budget(hass, entry, 11040)
    assert adapter.calls[-3:] == [("phases", 3), ("current", 16), ("allow", True)]


async def test_manueller_strom_unter_minimum_wird_abgelehnt(
    hass: HomeAssistant, monkeypatch
) -> None:
    from homeassistant.exceptions import ServiceValidationError

    entry, _adapter = await setup_entry(hass, monkeypatch)
    ids = entity_ids_by_key(hass, entry)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number", "set_value", {"entity_id": ids["manueller_ladestrom"], "value": 3},
            blocking=True,
        )


async def test_ohne_hems_praefix_dauerhaft_manuell(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await setup_entry(hass, monkeypatch, hems_entity_prefix=None)
    ids = entity_ids_by_key(hass, entry)
    assert "hems_steuerung_aktiv" not in ids
    assert "hems_lebenszeichen" not in ids
    assert "hems_soll_ladestrom" not in ids
    assert "manueller_ladestrom" in ids
    assert adapter.calls == [("allow", False)]
    assert _control(entry).status == "manuell"
