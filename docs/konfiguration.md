# Konfiguration

Keine Umgebungsvariablen und keine Geheimnisse: die go-e-Modbus-Schnittstelle hat keine
Anmeldung. Alle Werte speichert Home Assistant im Config-Entry.

## Einrichtung (`entry.data`)

| Feld | Default | Bedeutung |
|---|---|---|
| `display_name` | `go-e <Seriennummer>` | Gerätename, daraus `<provider_prefix>` |
| `host` | – | IP-Adresse der Wallbox |
| `port` | 502 | Modbus-Port |
| `unit_id` | 1 | Modbus-Geräteadresse |
| `control_path` | `hems_watt`; fehlt bei älteren Einträgen = `hems_watt` mit Präfix, sonst `manuell` | Befehlsweg, siehe unten; mit Präfix auch in den Optionen umstellbar |
| `hems_entity_prefix` | leer | HEMS-`entity_prefix` bzw. Anschlussname im Weg `evms`; nur bei `manuell` leer |
| `phase_mode` | `automatisch` | `automatisch`, `fest_1`, `fest_3` |

Unique ID: Seriennummer der Wallbox.

## Optionen (`entry.options`, Änderung lädt neu)

| Feld | Default | Bereich | Bedeutung |
|---|---|---|---|
| `update_interval_seconds` | 5 | 1–60 | Abfrageintervall; bei Ausfall 30 s |
| `keepalive_seconds` | 30 | 5–300 | Sollwert erneut senden |
| `hems_timeout_factor` | 3 | 2–10 | Frist ohne Lebenszeichen × Zykluszeit (HEMS und EVMS); nur mit Präfix |
| `phase_switch_delay_seconds` | 300 | 0–3600 | Sperrzeit zwischen zwei Phasenwechseln in den Watt-Wegen |
| `control_path` | aus der Einrichtung | `hems_watt`, `evms`, `manuell` | Befehlsweg, nur mit Präfix; Vorrang vor dem Wert der Einrichtung |

## SkytechHEMS-Seite

Beispiel der HEMS-Gerätekonfiguration: [Vertrag](../contract/contract_hems_wallbox_provider/contract_hems_wallbox_provider.md#hems-konfiguration).
`phase_mode` muss zu HEMS `phases` passen: `automatisch` ↔ `"1,3"`, `fest_1` ↔ `"1"`,
`fest_3` ↔ `"3"`.

## Watt-Wege (Watt-Ladeprotokoll 1) — implementiert, Hardware offen

[Watt-Vertrag mit HEMS](../contract/contract_hems_wallbox_provider/watt_contract.md),
[Protokoll 1](../contract/contract_hems_wallbox_provider/charging_protocol.md) und
[EVMS-Vertrag 0.4](../contract/contract_evms_wallbox_provider/contract_evms_wallbox_provider.md)
sind autoritativ. Seit 07.12.2026 (D-008) wählt der Befehlsweg die Quelle des Budgets:

| Befehlsweg | Präfix | Budget aus | Zusatzprüfung |
|---|---|---|---|
| `hems_watt` | HEMS-`entity_prefix` | `input_number.ems_<prefix>_anforderung_leistung_w` | `sensor.hems_schnittstelle → ladeziele.<prefix>` bestätigt dasselbe Budget für die eigene Zuordnung, `anbindung: wallbox_provider` |
| `evms` | eigener Anschlussname | `sensor.evms_schnittstelle → anschluesse.<prefix>` | EVMS-Lebenszeichen frisch, HEMS-Lebenszeichen frisch, `ladeziele.<hems_prefix>.leistung_w` (`anbindung: evms`) ≥ EVMS-Budget |
| `manuell` | leer | Schalter/`number`/`select` | – |

Fehlt eine Voraussetzung, stoppt der Provider. Die Umrechnung (`watt.py`) übernimmt die
Regel des HEMS-Ampere-Modus: Start mit der höchsten Phasenzahl, deren Mindeststrom das
Budget trägt; während der Ladung nur bei Bedarf umschalten, mit Sperrzeit; Spannung gemessen
(180–260 V), sonst 230 V; Strom immer abgerundet, unter 6 A Stopp. Die Rückmeldung (Zähler,
Zuordnung, Istleistung, Grenzen, `energie_wh` aus dem Gesamtzähler, Steckzustand,
Befehlsweg, RFID-Scan) steht in `sensor.wallbox_provider_schnittstelle`. RFID ist noch nicht
umgesetzt (`rfid_scan` immer leer); Verhalten und Standardwerte werden an der Hardware geprüft.
