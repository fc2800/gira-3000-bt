# Gira 3000 BT 2.1.0 – Geführte BLE-Einrichtung

Neue Gira-Geräte werden aus dem Bluetooth-Empfang ausgewählt und automatisch als Jalousie, Thermostat oder Sensor erkannt. Bei Aktoren wird die Verbindung vor dem Anlegen geprüft; Sensoren werden passiv aufgenommen.

## Aktualisieren

Den vollständigen Ordner `custom_components/gira_system_3000` aus dieser Version nach `/config/custom_components/` kopieren und Home Assistant neu starten. Vorhandene Einträge und Entitäten weiterverwenden; für dieses Update ist keine erneute Kopplung erforderlich. Mindestversion: Home Assistant 2025.12.0.

## Neue Geräte

`Einstellungen → Geräte & Dienste → Integration hinzufügen → Gira 3000 BT`: Gerät auswählen, Namen vergeben und bei Aktoren den Koppelmodus am Gerät aktivieren und bestätigen.

- Jalousie: STOP wird gesendet und beendet eine laufende Fahrt.
- Thermostat: Der eingegebene Sollwert wird gesendet. Zum Beibehalten den bisherigen Sollwert eingeben.
- Sensor: Keine Kopplung und kein Steuerbefehl.

Die Prüfverbindung wird anschließend geschlossen. Bestehende Geräte werden beim HA-Start weiterhin passiv geladen.

## Weitere enthaltene Änderungen

Raumtemperatursensor für Thermostate, verbesserte Temperaturdekodierung und Aktionen `gira_system_3000.ble_connect` / `gira_system_3000.ble_disconnect` für Diagnosen. `heating` und `idle` geben den berechneten Heizbedarf wieder; `hvac_action_source: estimated` kennzeichnet dies. Die Anzeige bestätigt keine Relaisstellung.

Prüfstatus und Grenzen: [Prüfprotokoll](pruefung-2.1.0.md). Die neue Zusammenstellung wurde nicht an realen BLE-Geräten getestet.

Details und Quellen: [Einrichtung](einrichtung.md) · [Changelog](../CHANGELOG.md).

Für zukünftige Benachrichtigungen im Repository `Watch → Custom → Releases` wählen. Quelle: [GitHub-Abonnements](https://docs.github.com/en/subscriptions-and-notifications/how-tos/managing-subscriptions-for-activity-on-github/viewing-your-subscriptions).

## English

Version 2.1.0 adds guided Bluetooth setup with automatic device identification. Activate pairing on the actuator and confirm it in the dialog. Setup sends STOP to a shutter or the entered setpoint to a thermostat, then closes the test connection. Sensors remain passive. Existing entries are retained; replace the complete integration folder and restart Home Assistant. Requires HA 2025.12.0 or later. Heating activity is an estimate based on target versus current temperature. This combined version has not been tested on physical devices.
