# Roadmap

| Schritt | Stand |
|---|---|
| Vertrag 1.1, Umsetzungsplan | erledigt 07.10.2026 |
| Lesen und Entities (go-e Modbus) | umgesetzt, an Hardware ungeprüft |
| Steuerung, HEMS-Anbindung, Lebenszeichen, manueller Betrieb | umgesetzt, an Hardware ungeprüft |
| Phasenwechsel „durchreichen" | umgesetzt, `psm`-Werte an Hardware zu bestätigen |
| Hardware-Abnahme | offen — [hardware-abnahme.md](hardware-abnahme.md) |
| RFID-Erkennung als HA-Ereignis | Folgeversion (optional) |
| Weitere Hersteller | als neue Adapter |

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
