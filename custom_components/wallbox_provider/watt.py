"""watt.py — Watt-Ladeprotokoll 1 im Provider: Budget prüfen, in Strom und Phasen umrechnen.

Verträge: Watt-Ladeprotokoll 1 (`contract/contract_hems_wallbox_provider/charging_protocol.md`)
und EVMS ↔ Provider 0.5. Die Umrechnung übernimmt die Regel des HEMS-Ampere-Modus (Standardwerte,
an der Hardware zu prüfen):

- Start aus 0 W: höchste zulässige Phasenzahl, deren Mindeststrom das Budget trägt.
- Während der Ladung nur umschalten, wenn nötig: runter, wenn die aktuelle Phasenzahl den
  Mindeststrom nicht mehr trägt; hoch, wenn sie am Höchststrom ist und eine höhere ihn trägt.
  Zwischen zwei Wechseln liegt die Sperrzeit.
- Spannung je Phase gemessen; außerhalb 180–260 V oder fehlend gelten 230 V.
- Strom = Budget / (Phasen × Spannung), immer abgerundet, nie über dem Höchststrom; unter dem
  Mindeststrom gilt Stopp. Nie aufrunden.

Bewusst ohne Home-Assistant-Import: reine Logik, ohne HA-Instanz testbar.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_VOLTAGE_V = 230.0
PLAUSIBLE_VOLTAGE = (180.0, 260.0)

PROBLEM_INVALID_BUDGET = "ungueltiger_sollwert"
PROBLEM_NO_CONFIRMATION = "keine_bestaetigung"
PROBLEM_NO_HEMS_BUDGET = "hems_budget_fehlt"


def voltage(value: float | None) -> float:
    """Gemessene Phasenspannung, sonst 230 V."""
    if (
        value is None
        or not math.isfinite(value)
        or not PLAUSIBLE_VOLTAGE[0] < value < PLAUSIBLE_VOLTAGE[1]
    ):
        return DEFAULT_VOLTAGE_V
    return float(value)


def watts_per_ampere(phases: int, voltages: Sequence[float | None]) -> float:
    """1-phasig: L1; 3-phasig: L1 + L2 + L3."""
    l1, l2, l3 = (voltage(v) for v in (list(voltages) + [None, None, None])[:3])
    return l1 if phases == 1 else l1 + l2 + l3


@dataclass(frozen=True, slots=True)
class WattPlan:
    """Ergebnis der Umrechnung. `current_a == 0` heißt Stopp."""

    phases: int
    current_a: int


def plan(
    budget_w: float,
    *,
    allowed_phases: Sequence[int],
    current_phases: int | None,
    running: bool,
    locked: bool,
    voltages: Sequence[float | None],
    min_a: int,
    max_a: int,
) -> WattPlan:
    """Phasenzahl und Strom für ein Budget. `locked` = Sperrzeit läuft (kein Wechsel erlaubt)."""
    allowed = sorted(set(allowed_phases)) or [1]
    floor_a = lambda phases: math.floor(budget_w / watts_per_ampere(phases, voltages))  # noqa: E731
    current = current_phases if current_phases in allowed else None

    if not running or current is None:
        selected = min(allowed)
        for phases in sorted(allowed, reverse=True):
            if floor_a(phases) >= min_a:
                selected = phases
                break
    elif locked:
        selected = current
    elif floor_a(current) < min_a:
        selected = min(allowed)
        for phases in sorted(p for p in allowed if p < current):
            if floor_a(phases) >= min_a:
                selected = phases
                break
    elif floor_a(current) >= max_a:
        selected = current
        for phases in sorted(p for p in allowed if p > current):
            if floor_a(phases) >= min_a:
                selected = phases
                break
    else:
        selected = current

    amps = min(floor_a(selected), max_a)
    return WattPlan(selected, amps if amps >= min_a else 0)


def limits(
    *,
    allowed_phases: Sequence[int],
    current_phases: int | None,
    running: bool,
    locked: bool,
    voltages: Sequence[float | None],
    min_a: int,
    max_a: int,
) -> tuple[float, float]:
    """Aktuell nutzbares Minimum und Maximum in W (Rückmeldung an HEMS bzw. EVMS).

    Läuft die Sperrzeit während einer Ladung, gilt nur die aktuelle Phasenzahl.
    """
    allowed = sorted(set(allowed_phases)) or [1]
    usable = [current_phases] if running and locked and current_phases in allowed else allowed
    minimum = min_a * watts_per_ampere(min(usable), voltages)
    maximum = max_a * watts_per_ampere(max(usable), voltages)
    return math.ceil(minimum), math.floor(maximum)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def hems_watt_budget(
    helper: str | None, hems_attributes: Mapping[str, Any] | None, prefix: str, assignment: str
) -> tuple[float, str | None]:
    """Budget im Weg `hems_watt`: der Helfer, solange der HEMS-Commit Weg und Zuordnung bestätigt.

    Pflicht 4 des Watt-Ladeprotokolls (seit 08.12.2026): Der Betrag kommt aus dem Helfer, wie beim
    Battery-Provider. Das HEMS schreibt erst den Helfer und veröffentlicht dann den Commit; ein
    Vergleich der Beträge hätte bei jeder Budgetänderung kurz gestoppt. Ein Commit mit 0 stoppt
    weiter sofort.
    """
    try:
        value = float(helper) if helper is not None else None
    except (TypeError, ValueError):
        value = None
    if value is None or not math.isfinite(value) or value < 0:
        return 0.0, PROBLEM_INVALID_BUDGET
    target = ((hems_attributes or {}).get("ladeziele") or {}).get(prefix)
    if (
        not isinstance(target, Mapping)
        or target.get("anbindung") != "wallbox_provider"
        or target.get("zuordnung_id") != assignment
    ):
        return 0.0, PROBLEM_NO_CONFIRMATION
    confirmed = _number(target.get("leistung_w"))
    if confirmed is None or confirmed < 0:
        return 0.0, PROBLEM_NO_CONFIRMATION
    if confirmed == 0:
        return 0.0, None
    return value, None


def evms_budget(
    evms_attributes: Mapping[str, Any] | None,
    hems_attributes: Mapping[str, Any] | None,
    connector: str,
    assignment: str,
) -> tuple[float, str | None]:
    """Budget im Weg `evms`: an die eigene Zuordnung gebunden, vom HEMS für diesen Weg vergeben."""
    entry = ((evms_attributes or {}).get("anschluesse") or {}).get(connector)
    if not isinstance(entry, Mapping) or entry.get("zuordnung_id") != assignment:
        return 0.0, PROBLEM_NO_CONFIRMATION
    budget = _number(entry.get("leistung_w"))
    if budget is None or budget < 0:
        return 0.0, PROBLEM_INVALID_BUDGET
    if budget == 0:
        return 0.0, None
    hems_prefix = entry.get("hems_prefix")
    hems = (
        ((hems_attributes or {}).get("ladeziele") or {}).get(hems_prefix)
        if isinstance(hems_prefix, str)
        else None
    )
    granted = (
        _number(hems.get("leistung_w"))
        if isinstance(hems, Mapping) and hems.get("anbindung") == "evms"
        else None
    )
    if granted is None or granted < 0:
        return 0.0, PROBLEM_NO_HEMS_BUDGET
    if granted == 0:
        return 0.0, None  # Null im HEMS-Commit gilt sofort.
    # Kein Betragsabgleich (Vertrag 0.5): das EVMS darf das HEMS-Budget nur kürzen und gilt
    # wie der Helfer im Weg hems_watt; geprüft werden Weg, Zuordnung und Lebenszeichen.
    return budget, None
