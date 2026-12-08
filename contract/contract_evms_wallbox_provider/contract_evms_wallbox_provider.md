# Vertrag: Skytech EVMS ↔ Skytech HEMS Wallbox Provider

**Version: 0.6 — 08.12.2026. Status: Provider implementiert und softwaregetestet (Befehlsweg `evms`, RFID-Scan noch `null`, Fahrzeugkennung nicht geliefert); EVMS implementiert und softwaregetestet (Add-on 0.2.0, 08.12.2026); Hardware offen.**

## Verantwortung

EVMS verwaltet Fahrzeugidentität, Zuordnung und fahrzeugbezogene Einschränkungen.
Der Provider liest Gerätewerte, RFID-Scans und Fähigkeiten und setzt Wattbudgets
technisch in Strom, Phasen und Ladefreigabe um. Stationäre Speicher sind nicht beteiligt.

## Vorgesehene Richtung und Inhalt

Provider → EVMS über `sensor.wallbox_provider_schnittstelle`: stabile physische
Anschlusskennung, Verbindung/Zustand, Istleistung, Gesamt-/Sitzungsenergie mit Einheit,
aktuelle Grenzen und Phasenfähigkeiten, Freigabe/Sperrgrund, Messfrische sowie RFID-Scan.
EVMS → Provider über `sensor.evms_schnittstelle`: je physischem Anschluss zugeordnete
Fahrzeug-/Sitzungskennung, Budget in Watt, zulässige Fahrzeuggrenzen und Gültigkeit.

Das Feldschema steht im Abschnitt „Feldschema (0.4)“. Festgelegt am 07.12.2026: Es ist das
Watt-Ladeprotokoll 1 (`charging_protocol.md` bei den HEMS-Verträgen beider Repos) mit EVMS als Befehlsgeber; der
Anschluss wird über das im Provider vergebene Präfix erkannt. Was die go-e tatsächlich liefern
kann (Zählerstand, RFID), wird an der Hardware geprüft.

## Verbindliche Semantik des Zielbilds

- Ein Anschluss hat genau einen konfigurierten Befehlsgeber: HEMS, EVMS oder manuell.
- In EVMS-Betrieb akzeptiert der Provider keine direkte HEMS-Vorgabe für denselben Anschluss.
- Vorgaben sind an eine aktuelle Anschluss-/Fahrzeugzuordnung gebunden. Ein Wechsel
  entwertet alle älteren positiven Vorgaben; zunächst Stopp.
- Provider prüft EVMS-Frische UND die erhaltene HEMS-Gültigkeit. EVMS darf ein abgelaufenes
  HEMS-Budget nicht durch neue Veröffentlichungen verlängern.
- Null und ungültige/abgelaufene Vorgaben stoppen. Geräteausfall kann die Zustellung
  verhindern; ein geräteseitiger Watchdog ist an Hardware zu klären.
- Strom-/Phasenwahl bleibt innerhalb des Wattbudgets und aller wirksamen Grenzen.
  Phasenwechselverfahren, Toleranz und Timings sind Hardware-Abnahmepunkte.
- EVMS entscheidet über die Zulassung bekannter Fahrzeuge oder den freien Modus.
  Auch bei Gastladung ohne Fahrzeugkennung ist das Budget an den aktuellen
  Anschlussvorgang gebunden. Nach Neustart muss diese Zuordnung frisch bestätigt sein.
- Der Provider meldet verfügbare Erkennungsmerkmale mit ihrer Herkunft. Ob die
  Wallbox eine über Anschlüsse hinweg wiedererkennbare Fahrzeugkennung liefert,
  ist an Hardware zu prüfen. Fahrzeugplätze, RFID-Zuordnungen und die Wahl der
  betrieblichen Regelungswerte verwaltet EVMS zusammen mit dem HEMS-Ladepunkt.
  Der Provider empfängt über den gewählten Befehlsweg ein einziges Wattbudget.

## Feldschema (0.4)

**Anschluss.** Der Betreiber vergibt im Provider je Wallbox ein Anschluss-Präfix (Kleinbuchstaben,
Ziffern, Unterstriche, z. B. `goe_garage`) und wählt den Befehlsweg: `hems_watt` (direkt vom HEMS),
`evms` oder `manuell`; der bisherige Ampere-Weg (`hems_ampere`, Vertrag 2.1) ist veraltet (HEMS D-074).
Im Weg `hems_watt` ist das Präfix das HEMS-Präfix, im Weg `evms` die Anschlusskennung, die EVMS
mit dem HEMS-Ladepunkt verknüpft. Das Präfix bleibt beim Gerätetausch gleich.

**Provider → EVMS** in `sensor.wallbox_provider_schnittstelle`, je Anschluss mit Befehlsweg
`hems_watt` oder `evms`. Es gelten die Rückmeldefelder des Watt-Ladeprotokolls 1
(`ladevertrag_version`, `instanz_id`, `<a>_rueckmeldung_zaehler`, `<a>_zuordnung_id`,
`<a>_freigabe`, `<a>_sperrgrund`, `<a>_istleistung_w`, `<a>_minimum_w`, `<a>_maximum_w`,
`<a>_energie_wh`) mit `<a>` = Anschluss-Präfix, dazu:

| Attribut | Typ | Inhalt |
|---|---|---|
| `<a>_befehlsweg` | `hems_watt`, `evms`, `manuell` | Konfigurierter Befehlsgeber des Anschlusses |
| `<a>_verbunden` | Bool oder null | Fahrzeug angesteckt; null = unbekannt |
| `<a>_fahrzeugkennung` | String oder null, optional | Vom Fahrzeug gemeldete, über Anschlüsse hinweg wiedererkennbare Kennung (z. B. aus ISO 15118), wie gelesen. Fehlt oder null, wenn das Gerät keine liefert. Seit 0.6; der Provider liefert sie noch nicht (go-e: an der Hardware zu prüfen) |
| `<a>_rfid_scan` | Objekt oder null | Jüngster Scan seit Prozessstart: `scan_id` (neu je Lesung, nie wiederverwendet), `kennung` (UID wie gelesen, Länge und führende Nullen erhalten), `gelesen_um` (Gerätezeit, sonst Empfangszeit) und `quelle`. Null, solange der Provider keine Lesung kennt |

`<a>_zuordnung_id` wechselt beim Anstecken, bei einem neuen Provider-Prozess und bei jedem
Wechsel des Befehlswegs. `<a>_minimum_w` und `<a>_maximum_w` rechnen Phasenlage, Umschaltsperre,
Mindest- und Höchststrom ein (Umrechnung siehe unten).

**EVMS → Provider** in `sensor.evms_schnittstelle`, Attribut `anschluesse`: Objekt mit Schlüssel
`<a>` und den Feldern `zuordnung_id` (die zuletzt vom Provider gemeldete Zuordnung, an die das
Budget gebunden ist), `leistung_w` (Wattbudget, 0 = Stopp) und `hems_prefix` (HEMS-Ladepunkt,
aus dem das Budget stammt). Dazu das EVMS-Lebenszeichen `evms_zyklus_zaehler` und
`evms_zyklus_intervall_s`. Der Provider liest **keinen** Helfer für den Weg `evms`.

**Prüfungen des Providers vor jeder positiven Ausgabe im Weg `evms`:** EVMS-Lebenszeichen frisch
(Frist 3 × Intervall, sonst 90 s); `zuordnung_id` gleich der eigenen aktuellen; HEMS-Lebenszeichen
frisch und `ladeziele[hems_prefix]` mit `anbindung = evms`. Fehlt eine Voraussetzung: Stopp.
Wirksam ist das EVMS-Budget, ohne Abgleich mit HEMS-`leistung_w` (seit 08.12.2026, wie
Pflicht 4 des Watt-Ladeprotokolls; vorher Stopp, wenn das EVMS-Budget höher war). HEMS 0 ⇒ Stopp.
Das EVMS nimmt den Betrag aus dem HEMS-Helfer und darf ihn nur kürzen. Ein abgelaufenes
HEMS-Budget kann es nicht verlängern, weil HEMS-Lebenszeichen und `anbindung` geprüft werden.

**Umrechnung Watt → Strom und Phasen (Standardwerte, an der Hardware zu prüfen).** Übernommen aus
dem HEMS-Ampere-Modus: beim Start aus 0 W die höchste zulässige Phasenzahl, deren Mindeststrom das
Budget trägt; während der Ladung nur umschalten, wenn die aktuelle Phasenzahl das Budget nicht
mehr trägt (runter) oder am Höchststrom ist und eine höhere Phasenzahl es trägt (hoch); Sperrzeit
zwischen Wechseln 300 s; Spannung je Phase gemessen, außerhalb 180–260 V oder fehlend 230 V;
Strom = Budget / (Phasen × Spannung), immer abgerundet, nie unter dem Mindeststrom. Alle Werte im
Provider einstellbar.

## RFID zur externen Verarbeitung

RFID soll ausschließlich die externe Fahrzeugzuordnung unterstützen; die go-e soll
mit offener Zugangskontrolle weiter durch den Provider steuerbar bleiben.
Das ist eine zu prüfende Anforderung, keine bestätigte Geräteeigenschaft.

Ein Scan besteht fachlich aus Anschluss, Kartenkennung und eindeutiger neuer Scan-Kennung
beziehungsweise Geräte-Lesezeit plus Bootkennung. Dieselbe Karte zweimal vorhalten
muss zwei Scans ergeben. Der letzte gespeicherte Kartenwert ist kein neuer Scan.
Beim Start keinen restaurierten Kartenwert als Ereignis ausgeben. Empfangszeit und
Geräte-Lesezeit unterscheiden; ein erst später abgefragter Wert beweist keine neue Lesung.
Verpasste Scans durch Polling sind als Grenze zu prüfen.

Die Zuordnung eines Scans zum Ladevorgang bewertet EVMS. Ein Scan zählt, wenn er
bis zu 2 Minuten vor dem Anstecken oder zu einem beliebigen Zeitpunkt bis zum
Abstecken erfolgt. Die Frist ist im EVMS einstellbar und wird an der Hardware
bestätigt. Der Provider muss Scans daher auch ohne angestecktes Fahrzeug melden.

Modbus `RFID_CARD` dokumentiert die letzte UID, aber keinen Ereigniszähler.
Die lokale API listet `lri`, `lrr` und `rde`; Firmwareunterstützung, Zugriffsbedingungen
und Nebenwirkungen sind offen. Kartenfreigabe (`UNLOCKED_BY`) ist etwas anderes als UID.
Normierung muss UID-Länge und führende Nullen erhalten; niemals einfach Nullen abschneiden.

**Erkennung (08.12.2026).** Eine Fahrzeugkennung der Wallbox hat Vorrang vor RFID; RFID ist der
Ersatz, solange das Gerät keine liefert (Entscheidung 21.10.2026, bestätigt 08.12.2026). Dieselbe
Karte ordnet ein Fahrzeug nur einem laufenden Vorgang zu; an einem zweiten Ladepunkt gibt es nur
einen Hinweis. Unbekannte Kennungen ignoriert EVMS.

Quellen, geprüft am 21.10.2026:
- [go-e Modbus](https://github.com/goecharger/go-eCharger-API-v2/blob/main/modbus-en.md)
- [go-e API-Felder](https://github.com/goecharger/go-eCharger-API-v2/blob/main/API_KEYS_FIRMWARE/apikeys-en.md)
- [go-e Zugangskontrolle](https://go-e.com/de-de/support/faqs)

Offen: Modell/Firmware, Scans im offenen Modus, bekannte/nicht angelernte Karten,
Laden während Scan, gleicher Chip erneut, Reset bei Neustart, Transport und Scan ohne angestecktes Fahrzeug.
