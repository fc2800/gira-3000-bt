# Prüfprotokoll 2.1.0

Stand: 08.12.2026. Ergebnis: 37 Tests bestanden.

Python 3.13.18, Home Assistant 2025.12.0 und dessen festgelegte Bluetooth-Abhängigkeiten. Die Integrationsmodule und der HA-Config-Flow wurden tatsächlich importiert und ausgeführt; Bluetooth-Empfang, Verbindungsaufbau und GATT-Transport waren simuliert. Kein Hardwaretest und kein Test einer laufenden Benutzerinstallation.

| Bereich | Geprüft |
| --- | --- |
| Erkennung | Jalousie, beide Thermostat-Telegramme, beide Sensor-Telegramme, unbekannte/verkürzte/widersprüchliche Daten |
| Initialisierung | Kein Befehl vor Bestätigung; STOP bzw. eingegebener Sollwert; erst danach Eintrag erstellen |
| Sensor | Aufnahme ohne Verbindung oder Pairing |
| Verbindung | Pairing angefordert; Schreibantwort angefordert; Prüfverbindung geschlossen |
| Fehler | Fehlender aktiver Empfangsweg, Pairingfehler, nicht unterstütztes Pairing, Timeout, Schreibfehler und Abbruch |
| Einträge | Doppelte MAC-Adresse ausgeschlossen; Datenfelder address/name/device_type beibehalten |
| Eingabe | Sollwerte außerhalb 5–30 °C sowie unendliche/ungültige Zahlen abgewiesen |
| Diagnose | Manuelles Verbinden ohne Gerätebefehl; manuelles Trennen; 15-Sekunden-Freigabe gewöhnlicher Befehle |
| Thermostat | Temperaturdekodierung und Heizbedarf bei größerem/gleichem/kleinerem bzw. fehlendem Temperaturwert |
| HA | Beide Diagnoseaktionen registriert; Thermostatplattformen climate und sensor |
| Texte | Formular- und Fehlerschlüssel in Deutsch/Englisch vollständig |

Zusätzlich: Python-Syntax, JSON/YAML, lokale Dokumentationslinks und `git diff --check` geprüft. Die übernommenen Rollladen- und Boost-Funktionen wurden in dieser Zusammenstellung nicht erneut vollständig geprüft. Es wird keine vollständige Unterstützung aller späteren HA-Versionen oder aller Gira-Gerätevarianten behauptet.

## Wiederholen

Python 3.13 verwenden:

```sh
python3.13 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt
.venv/bin/python -m pytest -q tests/test_setup.py
```

Testquelle: [tests/test_setup.py](../tests/test_setup.py). Eingefrorene Testabhängigkeiten: [requirements.txt](../tests/requirements.txt).
