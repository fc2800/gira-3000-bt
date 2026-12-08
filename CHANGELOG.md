# Änderungen

## 2.1.0 – 08.12.2026

- Neue Geräte aus den empfangenen Gira-Broadcasts auswählen; Jalousie, Thermostat und Sensor automatisch anhand vollständiger bekannter Telegramme erkennen.
- Bei Aktoren Koppelmodus bestätigen und einen Befehl vor dem Anlegen des Eintrags prüfen: STOP für Jalousien, eingegebener Sollwert für Thermostate. Prüfverbindung danach schließen.
- Sensoren ohne Kopplung aufnehmen; doppelte MAC-Adressen ausschließen.
- Herstellerfilter auf `0x0584` ohne festes erstes Datenbyte umstellen; passive Geräte in die Entdeckung aufnehmen.
- Deutsche und englische Einrichtungsdialoge ergänzen; vorhandene Einträge und Rollladenoptionen erhalten.
- Vorherige Projektänderungen zusammenführen: Raumtemperatursensor, KNX-DPT-9-Temperaturdekodierung, berechneter Heizbedarf und manuelles BLE-Verbinden/Trennen bei Thermostaten.
- HACS-Verzeichnisangabe an `custom_components/gira_system_3000/` anpassen; Mindestversion auf Home Assistant 2025.12.0 setzen.
- README und Installationsanleitung auf den tatsächlich enthaltenen Home-Assistant-Code abstimmen.

Grundlagen: Projektpakete `261125_1430_Gira_Raumtemperatur.zip`, `261205_Gira_Heizstatus_Rev05.zip` und `261206_Gira_BLE_Einrichtung_2.1.0.zip`; GitHub-Basis `b938b065c203738365a35775905e56b44dc6cf37`.

[Anleitung](docs/einrichtung.md) · [Prüfung](docs/pruefung-2.1.0.md)
