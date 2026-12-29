"""Tests der Vorlagen-Anbindung: `.skytech/vorlage.json`, AGENTS.md-Blöcke, Weg nach main.

Den inhaltlichen Abgleich mit der Vorlage macht `bin/vorlage-abgleich.py` der Vorlage; hier wird
nur geprüft, dass die Anbindung formal vollständig ist und die Repo-Ergänzungen erhalten bleiben.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCKS = ["basis", "basis:pruefung", "profil:home-assistant", "profil:python"]


def test_vorlage_json_gueltig() -> None:
    data = json.loads((ROOT / ".skytech" / "vorlage.json").read_text(encoding="utf-8"))
    assert data["schema"] == 1
    assert re.fullmatch(r"[0-9a-f]{40}", data["fassung"])
    assert data["profile"] == ["home-assistant", "python"]
    assert "ausnahmen" not in data


def test_agents_bloecke_je_einmal_start_vor_ende() -> None:
    lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    starts = [line for line in lines if re.fullmatch(r"<!-- vorlage:.+:start -->", line)]
    ends = [line for line in lines if re.fullmatch(r"<!-- vorlage:.+:end -->", line)]
    assert len(starts) == len(ends) == len(BLOCKS)
    for name in BLOCKS:
        start = lines.index(f"<!-- vorlage:{name}:start -->")
        end = lines.index(f"<!-- vorlage:{name}:end -->")
        assert start < end


def test_keine_offenen_platzhalter() -> None:
    assert "{{" not in (ROOT / "AGENTS.md").read_text(encoding="utf-8")


def test_weg_nach_main_ohne_eigene_pruefung_auf_github() -> None:
    rules = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "ausschließlich im Arbeitsbranch `dev/dev`" in rules
    assert not (ROOT / "scripts" / "ci-fallback.sh").exists()
    workflows = {p.name for p in (ROOT / ".github" / "workflows").iterdir()}
    assert workflows == {"hacs.yml", "hassfest.yml"}


def test_repo_ergaenzungen_erhalten() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    ergaenzung = text.split("<!-- vorlage:basis:end -->", 1)[1].split("<!-- vorlage:profil:", 1)[0]
    assert "## Projektspezifische Ergänzungen zu den eisernen Regeln" in ergaenzung
    for punkt in ("Zu Regel 8, 10 und 11", "Zu Regel 16 (Verträge)"):
        assert punkt in ergaenzung
    assert "#18BCF2" in ergaenzung
    assert "| [contract/README.md](contract/README.md) |" in text
