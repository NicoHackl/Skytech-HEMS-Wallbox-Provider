"""Watt-Wege `hems_watt` und `evms` an der laufenden Integration (Vertrag EVMS ↔ Provider 0.4)."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant

import custom_components.wallbox_provider.heartbeat as heartbeat_module
from custom_components.wallbox_provider.interface import INTERFACE_ENTITY_ID
from tests.conftest import PREFIX, STATUS_ENTITY, make_state, setup_entry

WATT_ENTITY = f"input_number.ems_{PREFIX}_anforderung_leistung_w"
EVMS_ENTITY = "sensor.evms_schnittstelle"
_cycle = 0


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    now = [1000.0]

    class _FakeTime:
        @staticmethod
        def monotonic() -> float:
            return now[0]

    monkeypatch.setattr(heartbeat_module, "time", _FakeTime)
    return now


async def _hems(hass: HomeAssistant, ladeziele: dict | None = None) -> None:
    global _cycle
    _cycle += 1
    hass.states.async_set(STATUS_ENTITY, "", {"zyklus_zaehler": _cycle, "zyklus_intervall_s": 30,
                                              "ladevertrag_version": 1,
                                              "ladeziele": ladeziele or {}})
    await hass.async_block_till_done()


async def _evms(hass: HomeAssistant, anschluesse: dict) -> None:
    global _cycle
    _cycle += 1
    hass.states.async_set(EVMS_ENTITY, "", {"evms_zyklus_zaehler": _cycle,
                                            "evms_zyklus_intervall_s": 30,
                                            "anschluesse": anschluesse})
    await hass.async_block_till_done()


def _ziel(entry, watt: float, anbindung: str = "wallbox_provider") -> dict:
    return {PREFIX: {"anbindung": anbindung, "leistung_w": watt,
                     "zuordnung_id": entry.runtime_data.control.assignment}}


async def _start(hass, monkeypatch, path: str):
    entry, adapter = await setup_entry(hass, monkeypatch, control_path=path)
    await _hems(hass)
    await _hems(hass)  # zweite Probe: Lebenszeichen frisch
    adapter.calls.clear()
    return entry, adapter


# ---- hems_watt ----


async def test_hems_watt_bestaetigtes_budget_laedt(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await _start(hass, monkeypatch, "hems_watt")
    hass.states.async_set(WATT_ENTITY, "5000")
    await hass.async_block_till_done()
    assert adapter.calls[-1] == ("allow", False)  # Helfer ohne Bestätigung: Stopp
    assert entry.runtime_data.control.status == "keine_bestaetigung"

    await _hems(hass, _ziel(entry, 5000))
    assert adapter.calls[-3:] == [("phases", 3), ("current", 7), ("allow", True)]
    assert entry.runtime_data.control.status == "hems"


async def test_hems_watt_null_stoppt_sofort(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await _start(hass, monkeypatch, "hems_watt")
    hass.states.async_set(WATT_ENTITY, "5000")
    await _hems(hass, _ziel(entry, 5000))
    hass.states.async_set(WATT_ENTITY, "0")
    await hass.async_block_till_done()
    assert adapter.calls[-1] == ("allow", False)


async def test_anstecken_entwertet_altes_budget(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await _start(hass, monkeypatch, "hems_watt")
    hass.states.async_set(WATT_ENTITY, "5000")
    await _hems(hass, _ziel(entry, 5000))
    old = entry.runtime_data.control.assignment

    adapter.state = make_state(vehicle_connected=False)
    await entry.runtime_data.async_refresh()
    adapter.state = make_state(vehicle_connected=True)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.control.assignment != old
    assert adapter.calls[-1] == ("allow", False)


async def test_rueckmeldung_nach_protokoll(hass: HomeAssistant, monkeypatch) -> None:
    entry, _adapter = await _start(hass, monkeypatch, "hems_watt")
    before = hass.states.get(INTERFACE_ENTITY_ID).attributes[f"{PREFIX}_rueckmeldung_zaehler"]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    attrs = hass.states.get(INTERFACE_ENTITY_ID).attributes
    assert attrs["ladevertrag_version"] == 1
    assert attrs["instanz_id"]
    assert attrs[f"{PREFIX}_rueckmeldung_zaehler"] == before + 1
    assert attrs[f"{PREFIX}_zuordnung_id"] == entry.runtime_data.control.assignment
    assert attrs[f"{PREFIX}_istleistung_w"] == 0.0
    assert attrs[f"{PREFIX}_minimum_w"] == 1380  # 6 A × 230 V (L1)
    assert attrs[f"{PREFIX}_maximum_w"] == 11040  # 16 A × 690 V
    assert attrs[f"{PREFIX}_energie_wh"] == 1000.0
    assert attrs[f"{PREFIX}_verbunden"] is True
    assert attrs[f"{PREFIX}_befehlsweg"] == "hems_watt"
    assert attrs[f"{PREFIX}_rfid_scan"] is None


async def test_manuell_sperrt_im_watt_weg(hass: HomeAssistant, monkeypatch) -> None:
    entry, _adapter = await _start(hass, monkeypatch, "hems_watt")
    await entry.runtime_data.control.async_set_hems_enabled(False)
    entry.runtime_data.async_update_listeners()
    await hass.async_block_till_done()
    attrs = hass.states.get(INTERFACE_ENTITY_ID).attributes
    assert attrs[f"{PREFIX}_freigabe"] is False
    assert attrs[f"{PREFIX}_befehlsweg"] == "manuell"


async def test_wechsel_des_befehlsgebers_neue_zuordnung(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await _start(hass, monkeypatch, "hems_watt")
    control = entry.runtime_data.control
    hass.states.async_set(WATT_ENTITY, "5000")
    await _hems(hass, _ziel(entry, 5000))
    old = control.assignment
    await control.async_set_hems_enabled(False)
    await control.async_set_hems_enabled(True)
    assert control.assignment != old
    await _hems(hass, {PREFIX: {"anbindung": "wallbox_provider", "leistung_w": 5000,
                                "zuordnung_id": old}})
    assert adapter.calls[-1] == ("allow", False)
    assert control.status == "keine_bestaetigung"


async def test_eintrag_ohne_befehlsweg_meldet_nach_protokoll(
    hass: HomeAssistant, monkeypatch
) -> None:
    """Einträge aus der Zeit des Ampere-Wegs laufen als hems_watt (D-009)."""
    await setup_entry(hass, monkeypatch)
    attrs = hass.states.get(INTERFACE_ENTITY_ID).attributes
    assert attrs["ladevertrag_version"] == 1
    assert attrs[f"{PREFIX}_befehlsweg"] == "hems_watt"


# ---- evms ----


def _anschluss(entry, watt: float) -> dict:
    return {PREFIX: {"zuordnung_id": entry.runtime_data.control.assignment,
                     "leistung_w": watt, "hems_prefix": "ev1"}}


async def test_evms_budget_mit_hems_deckung(hass: HomeAssistant, monkeypatch) -> None:
    entry, adapter = await _start(hass, monkeypatch, "evms")
    assert entry.runtime_data.control.status == "kein_evms_lebenszeichen"
    await _evms(hass, _anschluss(entry, 3000))  # erste Änderung nach dem Start: frisch
    assert entry.runtime_data.control.status == "hems_budget_fehlt"
    assert adapter.calls[-1] == ("allow", False)

    hems = {"ev1": {"anbindung": "evms", "zuordnung_id": "e1", "leistung_w": 3000}}
    await _hems(hass, hems)
    assert adapter.calls[-3:] == [("phases", 1), ("current", 13), ("allow", True)]
    assert entry.runtime_data.control.status == "evms"


async def test_evms_ohne_hems_lebenszeichen_stoppt(
    hass: HomeAssistant, monkeypatch, clock
) -> None:
    entry, adapter = await _start(hass, monkeypatch, "evms")
    hems = {"ev1": {"anbindung": "evms", "zuordnung_id": "e1", "leistung_w": 3000}}
    await _hems(hass, hems)
    await _evms(hass, _anschluss(entry, 3000))
    await _evms(hass, _anschluss(entry, 3000))
    assert adapter.calls[-1] == ("allow", True)

    clock[0] += 200  # HEMS-Frist 90 s überschritten, EVMS meldet weiter
    await _evms(hass, _anschluss(entry, 3000))
    assert adapter.calls[-1] == ("allow", False)
    assert entry.runtime_data.control.status == "kein_hems_lebenszeichen"
