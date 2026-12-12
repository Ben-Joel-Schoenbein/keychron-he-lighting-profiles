# Windows-EXE für den Profil- und Effekt-Editor

Die Windows-Version bündelt Python, Tk und die USB-Bibliothek in `HELightingProfiles.exe`. Zum Benutzen brauchst du keine Python-Installation und keine Administratorrechte. Das Paket ist für Windows x64 vorgesehen.

## Fertigen Build herunterladen

1. Öffne im Repository unter **Actions** den Workflow **Windows app**.
2. Wähle einen erfolgreichen Lauf des gewünschten Zweigs. Die Erweiterung liegt zunächst in `feature/visual-effect-editor` beziehungsweise Pull Request #1, bis dieser übernommen wurde.
3. Lade unter **Artifacts** das Paket **HE-Lighting-Profiles-Windows-x64** herunter. GitHub verlangt für den Artifact-Download eine Anmeldung.
4. Entpacke das Artifact und anschließend `HE-Lighting-Profiles-Windows-x64.zip`. Starte **HELightingProfiles.exe** per Doppelklick.
5. Unter **JSON öffnen** kannst du `examples/custom-effects.json` laden. **Effekt erstellen…** und **Bearbeiten / Vorschau…** öffnen den visuellen Editor. Mit **JSON speichern** sicherst du deine Änderungen.

Die EXE öffnet ohne Dateiangabe die Konfiguration unter `%LOCALAPPDATA%\HELightingProfiles\profiles.json`, sofern dort eine liegt. Der Speicherdialog startet bei dieser Datei; du kannst auch einen anderen Ordner wählen. Speichern bleibt eine bewusste Aktion. Beispielprofile und importierte Dateien werden nicht automatisch überschrieben.

Du kannst eine JSON-Datei auch auf die EXE ziehen, um sie zu öffnen. Ein Startfehler wird unter `%LOCALAPPDATA%\HELightingProfiles\startup-error.log` protokolliert. Das Paket enthält den zugehörigen Quellcode, Lizenzhinweise, Build-Commit und SHA-256-Prüfsummen.

Die EXE ist die Konfigurationsoberfläche. **Auf Tastatur speichern** benötigt eine bereits installierte passende Projekt-Firmware mit Schema 2 und überträgt Konfigurationsdaten per USB. Sie installiert oder flasht keine Firmware. Die Hardwareprüfung der K10 HE ISO Silent/Ultra-Fast-Variante ist weiterhin offen. Details zum Effekt-Editor stehen in `docs/effect_editor_de.md` im Quellcodepaket oder Repository.

## Selbst bauen

Auf Windows mit Git und 64-Bit-Python 3.11 oder neuer, im gewünschten Repository-Zweig:

```powershell
py -3.11 -m venv .venv-exe
.venv-exe\Scripts\python.exe -m pip install -e ".[device]" "hidapi==0.16.0" "pyinstaller==6.22.3"
.venv-exe\Scripts\python.exe tools\gui_smoke.py
.venv-exe\Scripts\python.exe tools\build_windows.py
```

Verwende eine eigene Build-Umgebung für die EXE. Committe lokale Codeänderungen vor dem Build, damit das beigelegte Quellcodearchiv exakt zur EXE passt. Ergänze lokale virtuelle Umgebungen nicht zu Git.

Ergebnis: `dist/windows/HELightingProfiles.exe` und `.work/windows-package/HE-Lighting-Profiles-Windows-x64.zip`. Das Build-Skript startet die **fertige** EXE mit einem internen Selbsttest und prüft Tk, den Effekt-Editor, Datenformat und HID-Import. Dieser Test greift nicht auf eine Tastatur zu. Der Workflow baut weder Firmware noch Firmware-Releases.

PyInstaller erzeugt Windows-Programme auf Windows. Ein Linux-Build ist keine Windows-EXE. Der Workflow verwendet deshalb einen Windows-Runner. Er veröffentlicht ein zeitlich befristetes Actions-Artifact; für eine spätere dauerhafte Bereitstellung kann das geprüfte Paket in einen GitHub-Release übernommen werden. Das Paket ist derzeit nicht mit einem Windows-Code-Signaturzertifikat signiert.
