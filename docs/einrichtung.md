# Installation und Initialisierung – Version 2.1.0

## Bestehende Installation aktualisieren

1. Den bisherigen Ordner `/config/custom_components/gira_system_3000/` sichern.
2. Den vollständigen Ordner `custom_components/gira_system_3000` aus Version 2.1.0 nach `/config/custom_components/` kopieren. Vorhandene Dateien ersetzen; `translations` und `services.yaml` gehören dazu.
3. Home Assistant vollständig neu starten.
4. Vorhandene Geräte weiterverwenden. Sie müssen für dieses Update weder gelöscht noch neu gekoppelt werden. Eintragsdaten und bisherige Unique-IDs bleiben unverändert.

Das Gesamtpaket enthält die Einrichtung vom 06.12.2026 sowie Raumtemperatursensor und Thermostatänderungen aus den vorherigen Projektfassungen. Ein einzelnes früheres Ergänzungs-ZIP ersetzt dieses Gesamtpaket nicht.

Quelle: [Config Flow](../custom_components/gira_system_3000/config_flow.py), [Plattformen](../custom_components/gira_system_3000/__init__.py), [Änderungen](../CHANGELOG.md).

## Neuinstallation

Home Assistant ab 2025.12.0 und ein eingerichteter Bluetooth-Empfang werden vorausgesetzt. Für Jalousien und Thermostate muss der Empfangsweg aktive Verbindungen und die vom Gerät angeforderte Kopplung unterstützen. Reiner Broadcast-Empfang genügt nur für passive Sensoren.

- Manuell: Den oben genannten vollständigen Integrationsordner kopieren und Home Assistant neu starten.
- Bei Verwendung von HACS: `https://github.com/fc2800/gira-3000-bt` als benutzerdefiniertes Repository vom Typ Integration hinzufügen, Version 2.1.0 herunterladen und Home Assistant neu starten.

Quellen: [hacs.json](../hacs.json), [Bluetooth in Home Assistant](https://contributors.home-assistant.io/core/integrations/bluetooth/), [Proxy-Verbindungen und Pairing](https://bleak-esphome.readthedocs.io/en/latest/usage.html), [HACS: Custom Repositories](https://hacs.dev/docs/faq/custom_repositories/).

## Neues Gerät initialisieren

1. `Einstellungen → Geräte & Dienste → Integration hinzufügen → Gira 3000 BT` öffnen. Alternativ ein automatisch entdecktes Gira-Gerät konfigurieren.
2. Ein empfangenes, noch nicht eingerichtetes Gerät auswählen. Die MAC-Adresse dient zur Unterscheidung; der Typ wird aus dem Telegramm erkannt.
3. Falls noch kein bekanntes vollständiges Telegramm vorliegt: Gerät bedienen oder den nächsten Broadcast abwarten. Erneutes Bestätigen wartet bis zu 20 Sekunden auf ein passendes Telegramm.
4. Einen Gerätenamen vergeben.
5. Bei Jalousie oder Thermostat den Koppelmodus direkt am Gerät aktivieren und im Dialog bestätigen. Unmittelbar danach fortfahren. Die genaue Tastenkombination ist geräteabhängig; die Integration erkennt den Koppelmodus nicht automatisch.
6. Die Initialisierung sendet den folgenden Befehl und legt den Eintrag erst nach erfolgreicher Bluetooth-Schreibantwort an. Anschließend wird die Prüfverbindung geschlossen.

| Gerät | Initialisierung | Wirkung |
| --- | --- | --- |
| Jalousie/Rollladen | STOP | Eine laufende Fahrt wird beendet. |
| Thermostat | Eingegebene Solltemperatur, 5–30 °C | Der Sollwert wird gesendet. Zum Beibehalten den bisherigen Sollwert eingeben. |
| Licht-/Temperatursensor | Passiv aufnehmen | Keine Kopplung und kein Steuerbefehl. |

Die Schreibantwort bestätigt die Annahme der Daten. Eine zusätzliche Rückleseprüfung der mechanischen Reaktion oder der Sollwertübernahme findet nicht statt. Sensorwerte erscheinen mit den folgenden empfangenen Telegrammen.

Quelle: [Config Flow einschließlich Prüfverbindung](../custom_components/gira_system_3000/config_flow.py), [Befehle](../custom_components/gira_system_3000/gira_ble.py).

## Betrieb nach der Einrichtung

Beim Laden bestehender Einträge wird keine aktive Bluetooth-Verbindung aufgebaut. Steuerbefehle öffnen bei Bedarf eine Verbindung; nach dem letzten Befehl wird sie regulär nach 15 Sekunden freigegeben. Passive Messwerte benötigen keine dauerhafte Verbindung.

Für Thermostatdiagnosen gibt es zwei Aktionen unter `Entwicklerwerkzeuge → Aktionen`. Die Beispiel-Entität durch die eigene Thermostat-Entität ersetzen:

```yaml
action: gira_system_3000.ble_connect
target:
  entity_id: climate.mein_thermostat
```

```yaml
action: gira_system_3000.ble_disconnect
target:
  entity_id: climate.mein_thermostat
```

Eine manuell geöffnete Verbindung bleibt bis zum Trennen, Verbindungsabbruch oder Entladen bestehen und belegt einen Verbindungsslot. `ble_connected` zeigt den Verbindungszustand. Die Heizbedarfsanzeige braucht diese Diagnoseverbindung nicht.

Quellen: [BLE-Client](../custom_components/gira_system_3000/gira_ble.py), [Aktionen](../custom_components/gira_system_3000/services.yaml), [Thermostat](../custom_components/gira_system_3000/climate.py).

## Thermostatanzeige

| Anzeige | Bedeutung |
| --- | --- |
| `heating` | Solltemperatur größer als Isttemperatur |
| `idle` | Solltemperatur kleiner oder gleich Isttemperatur |
| Unbekannt | Mindestens eine Temperatur fehlt |
| `hvac_action_source: estimated` | Heizbedarf aus Temperaturen berechnet; keine bestätigte Relaisstellung |
| Raumtemperatur-Sensor | Empfangene Isttemperatur des Thermostats als eigene Sensor-Entität |

Der Betriebsmodus bleibt `heat`; `idle` ist kein Ausschaltbefehl. Der vorhandene Boost-Timer und die Positionskorrektur je Rollladen bleiben enthalten.

Quellen: [Thermostat](../custom_components/gira_system_3000/climate.py), [Sensoren](../custom_components/gira_system_3000/sensor.py), [Positionskorrektur](../custom_components/gira_system_3000/shutter_geometry.py).

## Meldungen bei der Einrichtung

| Meldung | Nächster Schritt |
| --- | --- |
| Kein neues Gerät empfangen | Reichweite und Bluetooth-Empfang prüfen; bei Sensoren den nächsten Broadcast abwarten. |
| Gerät noch nicht erkannt | Auf ein vollständiges unterstütztes Telegramm warten und erneut bestätigen. |
| Koppelmodus aktivieren | Am Gerät aktivieren, dann das Kontrollkästchen bestätigen. |
| Kein verbindungsfähiger Empfangsweg | Aktiven Adapter/Proxy und Reichweite prüfen. |
| Kopplung nicht unterstützt | Pairing-Unterstützung des verwendeten Adapters/Proxys prüfen. |
| Kopplung oder Befehl fehlgeschlagen | Gira-App-Verbindung schließen, Koppelmodus erneut aktivieren und wiederholen. |
| Bereits eingerichtet | Den vorhandenen Geräteeintrag verwenden. |

Quelle: [Deutsche Dialogtexte](../custom_components/gira_system_3000/translations/de.json).

## Über neue Versionen informiert werden

Im GitHub-Repository `Watch → Custom → Releases` wählen. Release-Benachrichtigungen hängen von den eigenen GitHub-Einstellungen ab; ein Stern allein ist kein Release-Abonnement. Änderungen und Installationshinweise stehen zusätzlich in den Release Notes und im [Changelog](../CHANGELOG.md).

Quellen: [GitHub: Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), [GitHub: Abonnements](https://docs.github.com/en/subscriptions-and-notifications/how-tos/managing-subscriptions-for-activity-on-github/viewing-your-subscriptions).
