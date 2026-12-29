# Changelog

Alle nennenswerten Änderungen an Skytech HEMS Wallbox Provider.
Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionierung nach [Semantic Versioning](https://semver.org/lang/de/).

Kategorien: `Hinzugefügt`, `Geändert`, `Veraltet`, `Entfernt`, `Behoben`, `Sicherheit`.

Einträge werden aus **Nutzersicht** formuliert.

## Weg nach main — 29.12.2026

- **Hinzugefügt:** `skytech-product.json` beschreibt das Produkt für die Überwachung durch Skytech X: Update-Entität, geprüfte Entitäten und Protokollfilter.
- **Geändert:** Skytech X prüft jeden Stand und schiebt grüne nach `dev/main`; nach `main` übernimmt sie nur der Repo-Besitzer. Arbeitsbranch ist `dev/dev`. Der Workflow für die Tests und `scripts/ci-fallback.sh` entfallen, HACS und hassfest prüfen weiter auf GitHub.

## Vorlagen-Anbindung — 14.12.2026

- **Geändert:** Das Projekt ist an die gemeinsame Vorlage angebunden (Profile home-assistant und python). Die Projektregeln stehen jetzt in Vorlagenblöcken plus projektspezifischen Ergänzungen; an der Integration ändert sich nichts.

## EVMS-Vorbereitung — 08.12.2026

- Vertrag EVMS-Provider 0.6: neues optionales Feld `<a>_fahrzeugkennung` (Fahrzeugkennung der Wallbox, Vorrang vor RFID). Der Provider liefert es noch nicht; ob die go-e eine Kennung kennt, wird an der Hardware geprüft.

- Vertrag EVMS-Provider 0.5 und Watt-Ladeprotokoll 1: Das EVMS ist in Software implementiert (Add-on 0.2.0). Im Provider ändert sich nichts.

- **Geändert:** Ändert das HEMS das Ladebudget, stoppt die Wallbox nicht mehr kurz. Sie übernimmt den neuen Wert sofort, sobald das HEMS den Steckvorgang bestätigt hat – wie beim Battery-Provider (Watt-Ladeprotokoll 1, Pflicht 4). Ein Budget von 0 stoppt weiter sofort.
- **Geändert:** Im Befehlsweg „Skytech EVMS“ gilt das EVMS-Budget ohne Abgleich mit dem HEMS-Betrag; das HEMS muss nur den Weg bestätigen, eine 0 vom HEMS stoppt sofort (Vertrag EVMS-Provider 0.5).

## EVMS-Vorbereitung — 07.12.2026

- **Entfernt: Ampere-Steuerung durch SkytechHEMS** (Ampere- und Phasenhelfer). Wallboxen ohne Befehlsweg laufen jetzt als „SkytechHEMS in Watt“ und laden erst, wenn das HEMS sie in der Klasse „Wallbox“ mit Wattbudget führt. Der Befehlsweg lässt sich in den Optionen umstellen. **Nur zusammen mit SkytechHEMS aktualisieren.**
- Neu beim Einrichten: **Befehlsweg** „SkytechHEMS in Watt“, „Skytech EVMS“ oder „Nur von Hand“. In den Watt-Wegen gibt HEMS oder EVMS ein Ladebudget in Watt vor; die Wallbox wählt selbst Strom und Phasen und lädt nur, wenn das Budget bestätigt ist.
- Neue Option **Sperrzeit zwischen zwei Phasenwechseln** (Standard 300 s).
- Im Watt-Weg beginnt nach dem Umschalten zwischen HEMS-/EVMS-Steuerung und „manuell“ eine neue Zuordnung; ein zuvor bestätigtes Budget gilt dann nicht mehr.
- Die Schnittstelle meldet in den Watt-Wegen Istleistung, nutzbare Grenzen, Zählerstand der Ladeenergie, Steckzustand und Befehlsweg; im Watt-Weg sperrt die Betriebsart „manuell“ die Zuteilung.
- Neue Zustände der Steuerung: „EVMS“, „Kein EVMS-Lebenszeichen“, „Budget nicht bestätigt“, „Kein HEMS-Budget“ (bis 08.12.2026: „Kein gedecktes HEMS-Budget“).
- Vertrag EVMS-Provider 0.4: Feldschema festgelegt – Rückmeldung je Anschluss nach Watt-Ladeprotokoll 1 plus Steckzustand, Befehlsweg und RFID-Scan; Budget vom EVMS in `sensor.evms_schnittstelle`; Standardwerte für die Umrechnung Watt → Strom/Phasen.
- Ampere-Vertrag 2.1 ist veraltet: die Ampere-Brücke entfällt zusammen mit der Watt-Umsetzung (P4); danach steuert das HEMS Wallboxen nur noch in Watt.

## EVMS-Vorbereitung — 06.12.2026

- Watt-Ladeprotokoll 1: neues optionales Feld `<prefix>_energie_wh` (gemessener Zählerstand der Ladeenergie in Wh). Liefert der Provider es, kann das HEMS Herkunft und Kosten der Ladeenergie in Data Insight auswerten. Im Provider noch nicht umgesetzt.
- Watt-Ladeprotokoll 1: Werteliste für `grund` festgelegt; Watt-Ladeziele heißen im HEMS jetzt `class: wallbox`. Für den Provider ändert sich nichts.
- Watt-Ladeprotokoll 1: optionale HEMS-Zusatzfelder der Wallbox-Klasse in `ladeziele`; der Provider darf sie ignorieren, für die Ansteuerung bleibt `leistung_w` maßgeblich.
- Umrechnung Watt → Strom/Phasen und Ermittlung der Istleistung als offenen Punkt des Providers festgehalten; HEMS und EVMS geben nur Watt vor.
- Vertrag EVMS-Provider 0.3: EVMS bewertet das Scanfenster (2 Minuten vor dem Anstecken bis zum Abstecken); der Provider soll Scans auch ohne angestecktes Fahrzeug melden. Reiner Entwurf, gemeinsam mit Skytech-EVMS.

## EVMS-Vorbereitung — 21.10.2026

- Zentralen Provider-Einstieg zu EVMS-Plan, Verträgen und offenen Punkten ergänzt.

- Bilaterale Watt- und EVMS-Verträge sowie Hardwareprüfpunkte ergänzt.
- Providerlaufzeit unverändert: RFID und Wattumsetzung noch nicht implementiert.
- Gemeinsames Arbeitspaket EVMS-P0/P1 mit SkytechHEMS, Skytech-EVMS und Data Insight.

## Unveröffentlicht

### Dokumentation — 06.12.2026

- Sollzustand der Watt-Ansteuerung und Prüfungen zu Ladestufen, RFID, Zähler und Ausfallverhalten ergänzt.

### Dokumentation — 26.11.2026

- Direktbetrieb ohne EVMS und geplante Vermittlung über EVMS erläutert. Der Vertragsentwurf berücksichtigt Gastladung und unterschiedliche Erkennungsmerkmale.

### Hinzugefügt — 20.10.2026

- **Neuer Sensor „Wallbox-Provider-Schnittstelle“** (`sensor.wallbox_provider_schnittstelle`, nur
  mit SkytechHEMS-Anbindung). Er meldet SkytechHEMS für jede Wallbox, ob sie geregelt werden darf.
  Gesperrt ist sie, wenn sie nicht erreichbar ist, einen Gerätefehler meldet oder kein Fahrzeug
  angeschlossen ist. SkytechHEMS gibt den Überschuss dann an andere Verbraucher (ab SkytechHEMS
  4.0.0).

### Geändert — 20.10.2026

- Das Lebenszeichen von SkytechHEMS kommt jetzt aus dessen Sensor „HEMS-Schnittstelle“
  (`sensor.hems_schnittstelle`) statt aus `sensor.skytech_hems_status`. **SkytechHEMS ab 3.0.0
  und diese Integration müssen zusammen aktualisiert werden** — sonst sieht die Wallbox kein
  Lebenszeichen und bleibt gestoppt.

### Hinzugefügt — 07.10.2026

- **Erste Version für go-e Charger Gemini** über lokales Modbus TCP. Beim Einrichten werden
  Adresse, optional das SkytechHEMS-Präfix und der Phasenbetrieb (automatisch, fest einphasig,
  fest dreiphasig) abgefragt. Die Wallbox wird an ihrer Seriennummer erkannt; eine zweite
  Einrichtung desselben Geräts wird abgelehnt, ungeeignete Firmware ebenfalls.
- **Messwerte:** Istleistung, Spannungen und Ströme je Phase, aktive Phasenzahl, Fahrzeug
  verbunden, lädt, Wallbox-Status, Fehler, Ladeenergie der Sitzung und gesamt. Fehlt ein Wert,
  ist der Sensor nicht verfügbar statt 0.
- **Steuerung durch SkytechHEMS:** Ladestrom und Phasenzahl folgen den HEMS-Sollwerten; 0 A
  stoppt das Laden. Ungültige Sollwerte stoppen ebenfalls und werden im Sensor „Steuerung"
  angezeigt.
- **HEMS-Lebenszeichen:** Bleibt es aus, stoppt das Laden; nach einem Neustart wird erst nach
  einem frischen HEMS-Zyklus geladen.
- **Manueller Betrieb:** Schalter „HEMS Steuerung" aus, dann Ladestrom und Phasenzahl von Hand.
- **Sollwert erneut senden:** alle 30 Sekunden (einstellbar), auch nach einem Fehler; ein
  Schreibfehler bleibt sichtbar, bis ein Befehl wieder ankommt.

### Dokumentation — 07.10.2026

- Vertrag mit SkytechHEMS auf Version 1.1, Umsetzungsplan, beantwortete offene Fragen,
  Projektregeln (`AGENTS.md`) und technische Doku.
