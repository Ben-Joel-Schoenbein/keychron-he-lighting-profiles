# Einrichtung und eigener Entwicklungsablauf

Das Projekt bildet deinen Wunsch nach frei anlegbaren Farbprofilen mit Effekten ab. Ein Farbprofil wird einem oder mehreren der drei HE-Profile zugewiesen. Die Firmware soll die gespeicherten Zuordnungen selbst ausführen, auch wenn der Editor geschlossen ist.

## Was du bereits ohne Tastatur ausprobieren kannst

1. Repository klonen und die Python-Umgebung wie im README installieren.
2. `python -m he_lighting gui` starten. Unter Windows ohne aktivierte Umgebung den vollständigen `.venv\Scripts\python.exe`-Pfad verwenden.
3. Ein Profil erstellen, Effekt/Farbe/Helligkeit/Geschwindigkeit auswählen und **Profil übernehmen** drücken.
4. Die drei HE-Dropdowns zuordnen und als JSON speichern. Bestehende JSON-Dateien können wieder geöffnet werden.
5. Mit `python tools/check.py` Datenformat und Firmware-Kern prüfen.

Der Editor enthält noch keine fertige Windows-EXE. Python mit Tk reicht; für die USB-Übertragung kommt `hidapi` hinzu. Ein Farbprofil darf bis zu 15 UTF-8-Bytes im Namen verwenden. Acht Profile und die drei Zuordnungen passen in den vorgesehenen 208-Byte-Datenblock. Gleichfarbige Tastenhintergründe und vorhandene QMK-Effekte sind implementiert; eigene Farben für jede einzelne Taste noch nicht.

## Firmware bearbeiten und bauen

CLion oder eine andere IDE kann dieses Repository öffnen. Die offiziellen QMK-Quellen liegen später zusätzlich unter `.work/`; sie werden automatisch für den jeweiligen Stand vorbereitet. Änderungen an deiner Erweiterung gehören nach `firmware/` oder in den Patch, nicht ausschließlich in den erzeugten Arbeitsordner.

Installiere QMK MSYS. Führe dort aus:

```bash
python tools/upstream.py prepare --submodules
python tools/upstream.py build
```

Die Werkzeuge verwenden den im Lockfile festgehaltenen offiziellen Commit. Ein eigener Keymap-Ordner `he_lighting` wird aus dem offiziellen `keychron`-Keymap erzeugt. Die beiden Integrationsstellen liegen im Keychron-HID-Dispatcher und am Ende seiner Profilwechselanzeige. Der RGB-Adapter wählt vorhandene Effekte; er überschreibt nicht jeden Frame mit einer statischen Farbe.

Das aktuelle Build-Ziel ist eine **ISO-Referenz**. Dass die Dateien kompilieren, bestätigt noch keine Unterstützung deiner Ultra-Fast-Hardware. Modell/SKU, vollständiger Launcher-Gerätename, Firmware mit Build-Datum sowie USB-VID/PID müssen mit dem passenden Quellprojekt und seiner Sensor-Unterstützung abgeglichen werden. Eine PID umzubenennen löst diese Aufgabe nicht. Details: [hardware.md](hardware.md).

## Konfiguration übertragen, sobald passende Firmware installiert und geprüft ist

Der Editor wird über USB verbunden. **USB-Geräte suchen** findet die Raw-HID-Schnittstellen. **Auf Tastatur speichern** prüft zunächst die projektspezifische Firmware-Antwort und überträgt dann die vollständige Konfiguration. Eine Originalfirmware ohne die Erweiterung wird abgelehnt. Die Funktion flasht keine Firmware.

Nach dem Speichern wählt die Tastatur anhand ihres aktiven HE-Profils das zugeordnete Farbprofil. Die vorhandenen Animationen laufen in der Firmware. Für die spätere Nutzung über Funk muss deshalb keine App ständig Farbwerte senden; dieser Betrieb ist dennoch auf realer, passender Hardware zu testen.

Speichere eine JSON-Kopie. Ein offizielles Firmware-Update ersetzt die Erweiterung. Für ein aktualisiertes eigenes Build wird die Erweiterung auf den neuen Quellstand angewendet und erneut gebaut. Einstellungen können dabei eine Migration benötigen. Der lokale Ablauf und die Prüfung auf GitHub stehen in [upstream.md](upstream.md).
