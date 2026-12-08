"""Einheitstests der Umrechnung Watt → Strom/Phasen und der Budgetprüfung (watt.py)."""

from __future__ import annotations

import pytest

from custom_components.wallbox_provider.watt import (
    PROBLEM_INVALID_BUDGET,
    PROBLEM_NO_CONFIRMATION,
    PROBLEM_NO_HEMS_BUDGET,
    WattPlan,
    evms_budget,
    hems_watt_budget,
    limits,
    plan,
    voltage,
)

V = [230.0, 230.0, 230.0]


def _plan(budget, **over):
    args = dict(allowed_phases=[1, 3], current_phases=None, running=False, locked=False,
                voltages=V, min_a=6, max_a=16)
    args.update(over)
    return plan(budget, **args)


@pytest.mark.parametrize(("value", "expected"), [(None, 230.0), (150.0, 230.0), (270.0, 230.0),
                                                 (float("nan"), 230.0), (238.4, 238.4)])
def test_spannung_plausibel_sonst_230(value, expected) -> None:
    assert voltage(value) == expected


def test_start_mit_hoechster_tragfaehiger_phasenzahl() -> None:
    assert _plan(5000) == WattPlan(3, 7)  # 5000 / 690 = 7,2 → 7 A
    assert _plan(3000) == WattPlan(1, 13)  # 3-phasig nur 4 A, 1-phasig 13 A


def test_unter_minimum_stopp_nie_aufrunden() -> None:
    assert _plan(1300).current_a == 0  # 1300 / 230 = 5,65 → unter 6 A
    assert _plan(1380) == WattPlan(1, 6)


def test_strom_begrenzt_auf_maximum() -> None:
    assert _plan(20000) == WattPlan(3, 16)
    assert _plan(5000, allowed_phases=[1]) == WattPlan(1, 16)


def test_runter_wenn_aktuelle_phasenzahl_nicht_mehr_traegt() -> None:
    assert _plan(3000, current_phases=3, running=True) == WattPlan(1, 13)


def test_sperrzeit_haelt_phasenzahl() -> None:
    assert _plan(3000, current_phases=3, running=True, locked=True) == WattPlan(3, 0)


def test_hoch_nur_am_hoechststrom() -> None:
    assert _plan(4000, current_phases=1, running=True) == WattPlan(1, 16)  # 17 A → max, 3p 5 A
    assert _plan(5000, current_phases=1, running=True) == WattPlan(3, 7)
    assert _plan(3500, current_phases=1, running=True) == WattPlan(1, 15)


def test_gemessene_spannung_zaehlt() -> None:
    assert _plan(5000, voltages=[240.0, 240.0, 240.0]) == WattPlan(3, 6)  # 720 W/A


def test_grenzen() -> None:
    args = dict(allowed_phases=[1, 3], current_phases=3, voltages=V, min_a=6, max_a=16)
    assert limits(running=False, locked=False, **args) == (1380, 11040)
    assert limits(running=True, locked=True, **args) == (4140, 11040)


HEMS = {"ladeziele": {"wallbox": {"anbindung": "wallbox_provider", "zuordnung_id": "z1",
                                  "leistung_w": 4000}}}


def test_hems_watt_bestaetigt() -> None:
    assert hems_watt_budget("4000.0", HEMS, "wallbox", "z1") == (4000.0, None)


def test_hems_watt_zwischenstand_gilt_helfer() -> None:
    assert hems_watt_budget("5000", HEMS, "wallbox", "z1") == (5000.0, None)
    assert hems_watt_budget("3000", HEMS, "wallbox", "z1") == (3000.0, None)
    zero = {"ladeziele": {"wallbox": {**HEMS["ladeziele"]["wallbox"], "leistung_w": 0}}}
    assert hems_watt_budget("4000", zero, "wallbox", "z1") == (0.0, None)


@pytest.mark.parametrize(("helper", "assignment", "problem"), [
    ("4000", "z2", PROBLEM_NO_CONFIRMATION),   # alte Zuordnung
    ("unknown", "z1", PROBLEM_INVALID_BUDGET),
    ("-5", "z1", PROBLEM_INVALID_BUDGET),
])
def test_hems_watt_stoppt(helper, assignment, problem) -> None:
    assert hems_watt_budget(helper, HEMS, "wallbox", assignment) == (0.0, problem)


def test_hems_watt_falsche_anbindung() -> None:
    other = {"ladeziele": {"wallbox": {**HEMS["ladeziele"]["wallbox"], "anbindung": "evms"}}}
    assert hems_watt_budget("4000", other, "wallbox", "z1")[1] == PROBLEM_NO_CONFIRMATION


EVMS = {"anschluesse": {"goe": {"zuordnung_id": "z1", "leistung_w": 3000,
                                "hems_prefix": "ev1"}}}
HEMS_EV = {"ladeziele": {"ev1": {"anbindung": "evms", "zuordnung_id": "e9", "leistung_w": 3500}}}


def test_evms_gedeckt() -> None:
    assert evms_budget(EVMS, HEMS_EV, "goe", "z1") == (3000.0, None)


def test_evms_ohne_betragsabgleich() -> None:
    small = {"ladeziele": {"ev1": {**HEMS_EV["ladeziele"]["ev1"], "leistung_w": 2000}}}
    assert evms_budget(EVMS, small, "goe", "z1") == (3000.0, None)
    zero = {"ladeziele": {"ev1": {**HEMS_EV["ladeziele"]["ev1"], "leistung_w": 0}}}
    assert evms_budget(EVMS, zero, "goe", "z1") == (0.0, None)
    assert evms_budget(EVMS, None, "goe", "z1") == (0.0, PROBLEM_NO_HEMS_BUDGET)


def test_evms_fremde_zuordnung_und_null() -> None:
    assert evms_budget(EVMS, HEMS_EV, "goe", "z2") == (0.0, PROBLEM_NO_CONFIRMATION)
    zero = {"anschluesse": {"goe": {**EVMS["anschluesse"]["goe"], "leistung_w": 0}}}
    assert evms_budget(zero, None, "goe", "z1") == (0.0, None)
