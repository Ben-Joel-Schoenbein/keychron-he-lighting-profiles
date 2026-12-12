# Eigene Effekte über die Oberfläche erstellen

Der Editor erstellt wiederverwendbare Animationen aus Tastenbereichen und Zeitpunkten. Du benötigst dafür keine Programmierung. Mit einer passenden Projekt-Firmware führt die Tastatur die gespeicherten Animationen selbst aus; die PC-App ist anschließend nicht erforderlich. Die Übertragung erfolgt über USB. Die konkrete K10 HE ISO Silent/Ultra-Fast-Hardware und der Funkbetrieb sind weiterhin nicht als getestet freigegeben.

## Beispiel: rote WASD-Tasten und ein blauer Puls

1. Starte `python -m he_lighting gui examples/custom-effects.json`, um ein fertiges Beispiel zu öffnen. Für einen eigenen Anfang starte `python -m he_lighting gui`.
2. Wähle **Effekt erstellen…**. Gib dem Effekt einen Namen, beispielsweise „Gaming Puls“.
3. Bereich 1 umfasst zunächst alle Tasten. Die mitgelieferten Zeitpunkte erzeugen einen blauen Puls: Blau bei 0 ms, Schwarz bei 1000 ms, Blau bei 2000 ms. Mit **Farbe…** oder einem Hexwert wie `#0064ff` änderst du die Farben.
4. Wähle **+ Bereich**, dann **WASD**. Setze dessen einzigen Zeitpunkt bei 0 ms auf `#ff0000`. Weil dieser Bereich später in der Liste steht, überdeckt er den Puls auf den vier ausgewählten Tasten.
5. Klicke **Abspielen**, um die Animation zu prüfen. Der Schieberegler springt zu einer bestimmten Zeit. Mit **Zurück auf 0** setzt du die Vorschau zurück.
6. Wähle **Effekt übernehmen**. Wähle im gewünschten Farbprofil unter **Effekt** den Eintrag **Eigener Effekt** und unter **Eigene Animation** deinen Effekt. **Profil übernehmen** speichert diese Zuordnung im Editor.
7. Wähle das Farbprofil im Dropdown für **HE-Profil 1, 2 oder 3**. Speichere eine JSON-Kopie. **Auf Tastatur speichern** überträgt die Konfiguration ausschließlich an bereits installierte, kompatible Projekt-Firmware mit Schema 2.

Mehrere Farbprofile können denselben Effekt verwenden, beispielsweise mit unterschiedlicher Gesamthelligkeit. Die Effektbibliothek ist Teil der JSON-Datei und der Tastaturkonfiguration. Umbenennen eines Effekts aktualisiert seine Profilreferenzen. Ein noch zugewiesener Effekt kann nicht gelöscht werden. **Abbrechen** verwirft Änderungen im Effektfenster.

## Bereiche bearbeiten

Klicke einzelne Tasten an, um ihre Zugehörigkeit zum aktiven Bereich umzuschalten. Der gelbe Rand kennzeichnet die Auswahl. **Alle**, **WASD**, **Pfeile**, **Nummernblock** und **F-Tasten** ersetzen die Auswahl durch eine Gruppe; **Auswahl umkehren** markiert deren Gegenstück. Die Beschriftung entspricht deutschen physischen ISO-Positionen, unabhängig von deiner aktuellen Tastenbelegung.

Bereiche werden von oben nach unten gezeichnet. Der spätere Bereich gewinnt bei Überschneidungen, auch wenn seine Farbe Schwarz ist. **Hoch** und **Runter** verändern diese Reihenfolge. Tasten außerhalb aller Bereiche bleiben schwarz. Die Auswahl ist zunächst nur ein Rand in der Vorschau; sie verändert die Animation selbst erst als Bereichszuordnung.

## Zeitpunkte und Übergänge

Jeder Bereich beginnt bei **0 ms**. Weitere Zeitpunkte müssen eindeutig sein und aufsteigend innerhalb der Effektdauer liegen. Die Auflösung beträgt 10 ms. Die Farbe ist ein RGB-Hexwert; dunklere Farben erzeugen entsprechend geringere Helligkeit. **Zeitpunkt übernehmen** aktualisiert die Zeile. Beim Wechsel zu einer anderen Zeile oder einem anderen Bereich werden gültige Eingaben ebenfalls übernommen.

| Einstellung | Verhalten |
| --- | --- |
| Weich | RGB-Farbe wird bis zum nächsten Zeitpunkt linear interpoliert |
| Halten | Farbe bleibt bis zum nächsten Zeitpunkt unverändert und springt dann um |
| Letzter Zeitpunkt | Farbe bleibt bis zum Ende der Effektdauer stehen |
| Wiederholen aktiv | Am Ende beginnt die Animation wieder bei 0 |
| Wiederholen aus | Die Animation hält nach Ablauf ihre letzte Farbe |

Der letzte Zeitpunkt muss nicht am Ende liegen. Für eine nahtlose Schleife setze ihn ans Ende und verwende dort dieselbe Farbe wie bei 0 ms. Beim Ziehen der Vorschau wird auch der letzte Endpunkt sichtbar; die laufende Schleife springt dort zurück auf 0. Die Vorschau zeigt die RGB-Werte der Animation ohne die zusätzliche Helligkeitsabsenkung eines Farbprofils. Tatsächliche LED-Farben können vom Bildschirm abweichen.

**Dauer übernehmen** ändert die Länge, ohne Zeitpunkte zu skalieren. Vor einer Verkürzung müssen spätere Zeitpunkte verschoben oder entfernt werden. Bei eigenen Effekten gelten die gespeicherten Zeitpunkte und Farben; Grundfarbe und Standard-Geschwindigkeit des Farbprofils werden nicht verwendet. Dessen **Helligkeit** und **Beleuchtung aktiv** gelten weiterhin.

## Umfang und Firmwarewechsel

Diese Version erlaubt acht Farbprofile, vier eigene Effekte, je vier Bereiche und sechs Zeitpunkte pro Bereich. Ein Effekt dauert 100–60000 ms. Die Grenzen halten Speicherbedarf und Laufzeit auf dem Mikrocontroller überschaubar. Eigene Tastenreaktionen, Skripte und ein freier Shader-Editor sind nicht enthalten; der vorhandene Standard-Effekt „Tastenreaktion“ bleibt auswählbar.

Neue Farben, Bereiche und Zeitpunkte sind Konfigurationsdaten und brauchen nach Installation der erweiterten Firmware kein erneutes Flashen. Zusätzliche Effektalgorithmen oder größere Grenzen erfordern eine Codeänderung und ein neues Firmware-Build.

Alte JSON-Dateien mit Schema 1 werden beim Öffnen verlustfrei für die bisherigen Profile nach Schema 2 importiert. Die neue USB-Version lehnt Schema-1-Firmware vor der Übertragung ab. Der EEPROM-Block wächst von 208 auf 1120 Bytes; ein Firmwarewechsel ist daher eine Speichermigration. Vor einem solchen Wechsel vorhandene HE-/Launcher-Einstellungen, Belegung und Makros exportieren, die Hardwarezuordnung prüfen und nach dem Wechsel entsprechend der geprüften Migration wiederherstellen. Der Editor führt kein Flashen aus.
