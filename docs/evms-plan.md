# EVMS: Plan und offene Punkte für den Wallbox-Provider

**Planungsstand 06.12.2026.**

Skytech EVMS erhält ein eigenes Repository. Die vollständige, projektübergreifende
Planung liegt dort; diese Seite ist der Einstieg für die Provider-Arbeit.

- [EVMS-Umsetzungsplan](https://github.com/NicoHackl/Skytech-EVMS/blob/agent/main/docs/umsetzungsplan.md)
- [Offene Fachentscheidungen](https://github.com/NicoHackl/Skytech-EVMS/blob/agent/main/docs/offene-punkte.md)
- [Prüfstand vor Hardwarelieferung](https://github.com/NicoHackl/Skytech-EVMS/blob/agent/main/docs/pruefstand.md)

## Regelwege und Zuständigkeiten

1. HEMS → EVMS → Wallbox-Provider: Fahrzeug-/Anschlusszuordnung im EVMS.
2. HEMS → Wallbox-Provider: direktes physisches Ladeziel.
3. HEMS → eigene HA-Automation: Betreiber implementiert die technische Ansteuerung.

HEMS teilt Wattbudgets zu. Der Provider soll Watt in zulässigen Ladestrom und Phasen
umsetzen. Ein physischer Anschluss hat genau einen Befehlsgeber; keine parallele
Direkt- und EVMS-Steuerung. Der Battery-Provider ist für diese Erweiterung keine Gegenstelle.

## Mit und ohne Fahrzeugverwaltung

**Mit EVMS** verknüpft der Betreiber den virtuellen HEMS-Ladepunkt mit einem
physischen Provider-Anschluss. EVMS ordnet für den aktuellen Vorgang ein Fahrzeug
zu oder lässt im freien Modus einen Gast laden. Ein virtueller Fahrzeugplatz
trägt die Helfer und kann zeitlich nacheinander verschiedenen realen Autos
zugeordnet sein. Ob Priorität und Plan vom Ladepunkt oder vom Fahrzeug kommen,
ändert den Befehlsweg zum Provider nicht. Der Provider liefert Messungen,
Anschlussstatus und verfügbare Erkennungsmerkmale. So kann EVMS gemessene
Energie je Vorgang, Fahrzeug, Gastkennung und Ladepunkt auswerten.

**Ohne EVMS** ist die direkte HEMS-Steuerung in Ampere in beiden Projekten
implementiert. Der Betreiber hinterlegt das HEMS-Gerätepräfix im Provider und
wählt die HEMS-Steuerung. Der Provider liest die HEMS-Helfer und prüft das
HEMS-Lebenszeichen. Auch der geplante direkte Wattbetrieb kommt ohne EVMS aus.
HEMS ist dafür vorbereitet, die Umsetzung im Provider und die Hardwareabnahme
stehen aus. Die Konfigurationsbeispiele stehen im Ampere-Vertrag unten.

## Sollzustand und Abnahme der Watt-Ansteuerung

Für „Überschuss“ und „Schnell“ erhält der Provider über den konfigurierten Weg
ein gültiges Wattbudget. Er setzt eine zulässige Kombination aus Strom und
Phasen innerhalb dieses Budgets und der Gerätegrenzen um. Zurück meldet er
gemessene Leistung, Energie, Verbindung und aktuell nutzbare Grenzen. Die
Reservierung für andere Verbraucher berechnet HEMS anhand des Sollwerts.
Beim Wechsel auf „Schnell“ kann HEMS die Ladepunkt-Mindestauszeit überspringen.
Für die reale Wallbox gelten die technischen Schutzzeiten weiterhin.

Zur Freigabe am konkreten Modell prüfen: Welche Kombination bleibt bei einem
Budget zwischen zwei Ladestufen darunter? Wann darf ein Phasenwechsel erfolgen?
Welche Meldung belegt einen neuen Scan, eine Trennung oder einen Zählerreset?
Bei einem Verbindungsverlust prüfen, ob das Gerät einen Stopp noch empfangen
kann oder ein geräteseitiger Watchdog greift. Ergebnisse mit Modell und Firmware
festhalten und daraus mit EVMS das Feldschema und die Gültigkeitsfristen ableiten.

## Verträge

| Verbindung | Datei | Stand |
|---|---|---|
| HEMS → Provider, bisher | [Ampere-Vertrag 2.1](../contract/contract_hems_wallbox_provider/contract_hems_wallbox_provider.md) | Veraltet seit 07.12.2026, entfällt mit P4 |
| HEMS → Provider, neu | [Watt-Vertrag](../contract/contract_hems_wallbox_provider/watt_contract.md) | HEMS und Provider implementiert (D-008), Hardware offen |
| HEMS-Wattprotokoll | [Protokoll 1](../contract/contract_hems_wallbox_provider/charging_protocol.md) | Rückmeldungen und Zuordnungsbestätigung spezifiziert |
| EVMS ↔ Provider | [Vertrag 0.4](../contract/contract_evms_wallbox_provider/contract_evms_wallbox_provider.md) | Provider implementiert (ohne RFID), EVMS Entwurf |

Die Kopien liegen jeweils identisch in den beteiligten Repositories. Data Insight
und HEMS–EVMS sind im [EVMS-Vertragsindex](https://github.com/NicoHackl/Skytech-EVMS/blob/agent/main/contract/README.md) erreichbar.

## Nächste Arbeiten nach Lieferung

1. Modell, Firmware und angeschlossenes Fahrzeug festhalten.
2. RFID im offenen Modus prüfen: bekannte/nicht angelernte Chips, gleicher Chip
   erneut, Scan während Laden, Neustart und Ansteckreihenfolge.
3. Entscheiden, ob Modbus genügt oder die lokale API für Scan-Zeitpunkt/UID nötig ist.
   Keine alte UID als neuen Scan behandeln, führende Nullen und UID-Länge erhalten.
4. Wattumsetzung, Phasenwechsel und Grenzen (seit 07.12.2026 in Software, D-008) an der
   Hardware prüfen; danach die Ampere-Brücke (Vertrag 2.1) entfernen (HEMS D-074).
5. RFID-Scan in `<prefix>_rfid_scan` veröffentlichen, sobald das Geräteverhalten geklärt ist.
6. Zusammen mit EVMS und Data Insight die vollständigen Ladeabläufe und Historie prüfen.
7. [Hardware-Abnahme](hardware-abnahme.md) abschließen, dann gemeinsame Migration freigeben.

## Noch offen

Das go-e-Gerät ist noch nicht vorhanden. Sein Verhalten ist nicht bestätigt.
RFID soll nur der externen Zuordnung dienen und keine eigene go-e-Zugangssperre
voraussetzen. Ob das Gerät beim Anstecken eine über Vorgänge und Ladepunkte hinweg
wiedererkennbare Fahrzeugkennung liefert, ist ebenfalls zu prüfen. Bei einem
geteilten RFID-Chip bleibt die Fahrzeugidentität ohne weitere Zuordnung offen.
Scanfenster und Sitzungsgrenzen sind im [EVMS-Vertrag](../contract/contract_evms_wallbox_provider/contract_evms_wallbox_provider.md) festgelegt. Das Feldschema steht im EVMS-Vertrag 0.4; der Wiederanlauf ist offen.

### Offener Punkt: Umrechnung Watt ↔ Strom/Phasen und Istleistung

Festgelegt am 06.12.2026: Die gesamte Umrechnungs- und Ermittlungslogik liegt beim
Wallbox-Provider. HEMS und EVMS geben nur Watt vor und rechnen weder Ampere noch
Phasen. Bei eigener HA-Automation übernimmt diese die Rolle des Providers.

Seit 07.12.2026 umgesetzt (`watt.py`, D-008) mit den Standardwerten aus dem HEMS-Ampere-Modus;
an der Hardware zu prüfen (mit EVMS F-11 und der Hardware-Abnahme):

1. **Watt → Ampere/Phasen:** größte zulässige Kombination innerhalb des Budgets,
   nie aufrunden; Verhalten bei Budget zwischen zwei Ladestufen.
2. **Spannung:** gemessen je Phase oder fester Wert (230 V); Rückfall bei fehlender Messung.
3. **Phasenwechsel:** Schwellen, Hysterese, Mindestzeit zwischen Wechseln,
   Verhalten des Fahrzeugs während der Umschaltung.
4. **Gemeldete Grenzen:** wie `<prefix>_minimum_w`/`_maximum_w` aus aktueller
   Phasenlage, Umschaltsperre und Mindeststrom abgeleitet werden.
5. **Istleistung:** Quelle (Leistungsmessung der Wallbox oder Strom × Spannung),
   Abweichung bei Fahrzeugen, die weniger als den Sollstrom ziehen, Mittelung und
   Aktualisierungsrate.

### Zählerstand für Herkunft und Kosten

Seit 06.12.2026 sieht das Watt-Ladeprotokoll das optionale Feld `<prefix>_energie_wh` vor:
gemessener Zählerstand der Ladeenergie in Wh, nie geschätzt. Der Provider soll es aus dem
Energiezähler der Wallbox liefern (bei der go-e Gesamtenergie), im EVMS-Weg an EVMS, das es
durchreicht. Seit 07.12.2026 in den Watt-Wegen umgesetzt. Ohne das Feld kann Data Insight die Herkunft der Ladeenergie nicht bestimmen.
Bei der Hardware-Abnahme prüfen: Auflösung, Verhalten bei Neustart und Reset.
