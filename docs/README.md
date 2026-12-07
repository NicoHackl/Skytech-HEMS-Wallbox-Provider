# Dokumentation — Skytech HEMS Wallbox Provider

| Datei | Inhalt |
|---|---|
| [architektur.md](architektur.md) | Komponenten, Datenfluss, Invarianten |
| [api-referenz.md](api-referenz.md) | Entities und Adapter-Schnittstelle |
| [datenmodell.md](datenmodell.md) | `WallboxState`, normalisierte Werte |
| [konfiguration.md](konfiguration.md) | Config- und Options-Flow |
| [design-entscheidungen.md](design-entscheidungen.md) | Entscheidungs-Log |
| [bekannte-luecken.md](bekannte-luecken.md) | Grenzen und offene Hardwarepunkte |
| [hardware-abnahme.md](hardware-abnahme.md) | Prüfliste vor produktivem Einsatz |
| [test-strategie.md](test-strategie.md) | Testarten und Pflichtfälle |
| [roadmap.md](roadmap.md) | Umsetzungsstand |
| [sicherheit-datenschutz.md](sicherheit-datenschutz.md) | Netzwerk, Daten |
| [git-workflow.md](git-workflow.md) | Branch, Commits, Release |
| [entwicklerrichtlinien.md](entwicklerrichtlinien.md) | Struktur, Kommentare, Fehler |
| [nutzertexte.md](nutzertexte.md) | Formulierung sichtbarer Texte |

Die Schnittstelle zu SkytechHEMS ist im
[Vertrag](../contract/contract_hems_wallbox_provider/contract_hems_wallbox_provider.md) festgelegt;
diese Doku verlinkt ihn, statt gemeinsame Felder abweichend zu beschreiben. Planung:
[umsetzungsplan.md](../umsetzungsplan.md), [plan_v1.md](../plan_v1.md).

## EVMS-/Watt-Erweiterung — Software fertig, Hardware offen

[Watt-Vertrag mit HEMS](../contract/contract_hems_wallbox_provider/watt_contract.md) und
[EVMS-Vertrag](../contract/contract_evms_wallbox_provider/contract_evms_wallbox_provider.md)
sind die autoritativen Erweiterungsdokumente. Seit 07.12.2026 (D-008) setzt der Provider
Wattbudgets aus HEMS (`hems_watt`) oder EVMS (`evms`) in Strom und Phasen um (`watt.py`) und
meldet nach Protokoll 1 zurück; Einzelheiten in [Konfiguration](konfiguration.md). Ältere
Einträge ohne Befehlsweg laufen als `hems_watt`; den Ampere-Weg gibt es nicht mehr (D-009).

Offen: RFID-Scans (Feld vorhanden, immer leer) und die Prüfung aller Standardwerte an der
Hardware; die go-e ist noch nicht geliefert. Stand der Lücken: [bekannte Lücken](bekannte-luecken.md).

Einstieg für die weitere Arbeit: [EVMS-Plan und offene Punkte](evms-plan.md).
