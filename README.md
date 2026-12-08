# Gira 3000 BT – Home Assistant Integration 2.1.0

Lokale Bluetooth-Steuerung für Gira-System-3000-Jalousien und -Thermostate sowie Empfang von Licht-/Temperatursensoren. Die Integration nutzt den Bluetooth-Stack von Home Assistant mit lokalem Adapter oder ESPHome-Bluetooth-Proxies. MQTT ist für diese Integration nicht erforderlich.

[Installation und Initialisierung](docs/einrichtung.md) · [Änderungen](CHANGELOG.md) · [Release Notes 2.1.0](docs/release-2.1.0.md) · [Prüfprotokoll](docs/pruefung-2.1.0.md)

## Neu in 2.1.0

Gerät aus dem Bluetooth-Empfang auswählen; der Typ wird automatisch erkannt. Bei Jalousien und Thermostaten den Koppelmodus am Gerät aktivieren und im Dialog bestätigen. Die Einrichtung prüft einen STOP-Befehl beziehungsweise den eingegebenen Sollwert und schließt anschließend die Verbindung. Sensoren bleiben passiv.

## Aktualisieren

Den vollständigen Ordner `custom_components/gira_system_3000` nach `/config/custom_components/` kopieren und Home Assistant neu starten. Vorhandene Einträge bleiben erhalten. Mindestversion: Home Assistant 2025.12.0. Details einschließlich HACS und Erstinstallation stehen in der [Anleitung](docs/einrichtung.md).

## Funktionen

| Gerät | Funktionen |
| --- | --- |
| Jalousie/Rollladen | Auf, Ab, Stop, Position und optionale geometrische Positionskorrektur |
| Thermostat | Solltemperatur, Raumtemperatur, Boost, berechneter Heizbedarf und BLE-Diagnoseaktionen |
| Licht-/Temperatursensor | Passiver Empfang von Temperatur und Helligkeit |

`heating`/`idle` sind aus Soll- und Isttemperatur berechnet, keine bestätigte Relaisstellung. Die kombinierte Version wurde noch nicht an realen Geräten getestet; geprüfte Abläufe stehen im [Prüfprotokoll](docs/pruefung-2.1.0.md).

Für Versionshinweise auf GitHub `Watch → Custom → Releases` wählen. Quelle: [GitHub-Abonnements](https://docs.github.com/en/subscriptions-and-notifications/how-tos/managing-subscriptions-for-activity-on-github/viewing-your-subscriptions).

Implementierung: [Einrichtung](custom_components/gira_system_3000/config_flow.py), [Bluetooth](custom_components/gira_system_3000/gira_ble.py), [Thermostat](custom_components/gira_system_3000/climate.py), [Jalousie](custom_components/gira_system_3000/cover.py), [Sensoren](custom_components/gira_system_3000/sensor.py). Historische Protokollnotizen: [docs](docs/README.md).

## English

Local Home Assistant integration for Gira System 3000 BLE shutters, thermostats and light/temperature sensors. Uses Home Assistant Bluetooth and compatible ESPHome proxies; no MQTT broker is required. Version 2.1.0 adds guided discovery and an actuator command check during setup. Existing entries are retained. See the [release notes](docs/release-2.1.0.md#english).

Independent project; not affiliated with Gira. [MIT license](LICENSE.txt).
