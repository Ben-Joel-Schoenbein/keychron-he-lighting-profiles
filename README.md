# Keychron HE Lighting Profiles

Create named lighting presets, assign them to HE profiles 1–3, and keep the settings on the keyboard. Presets include brightness and either one of eight existing QMK effects or a reusable custom animation created visually from key selections and a colour timeline. The desktop editor is used for configuration over USB; the firmware is designed to select and render the assigned effect without a running PC app.

**Experimental development project. The reference build targets `keychron/k10_he/iso` from Keychron's public source. Compatibility with the newer K10 HE ISO Ultra-Fast hardware has not been established. Do not treat a successful build or a matching USB PID as confirmation that a firmware is suitable for your board. No hardware-validated release is provided.**

## Included

| Component | Purpose |
| --- | --- |
| Python/Tk editor | Create eight presets and four custom effects with keyboard selection, timeline, preview and HE assignments |
| USB configuration client | Transfer presets to an already-installed compatible project firmware |
| Portable C core | Validate configuration, stage complete transfers, verify CRC and save explicitly |
| QMK adapter | Select assigned effects and play custom RGB timelines onboard when the actual HE profile changes |
| Integration patch | Add a separate HID command and reapply settings after Keychron's profile indicator |
| Upstream tools | Pin an official Keychron commit, apply the extension, and check newer revisions |
| GitHub Actions | Host tests and an ARM reference build; a manual workflow checks the latest upstream |

Built-in effects: solid, breathing, rainbow cycle, horizontal/vertical rainbow, rainbow chevron, reactive and typing heatmap. Some generate their own colours.

**Custom effects:** select individual keys or groups in the ISO keyboard view, create up to four overlapping zones with six RGB keyframes each, choose linear/hold transitions and looping/one-shot playback, and preview the result. Name and reuse each effect across lighting presets, then assign those presets to HE profiles. Once compatible schema-2 firmware is installed, changing these definitions is a USB configuration upload, not a new firmware flash. See the [German effect-editor walkthrough](docs/effect_editor_de.md) and [example](examples/custom-effects.json).

## Standalone Windows executable

The **Windows app** Actions workflow builds and startup-tests `HELightingProfiles.exe` on Windows x64. Download its artifact, unpack the ZIP and start the EXE without a Python installation. The package includes examples, source, licenses and SHA-256 checksums. See the [German EXE guide](docs/windows_exe_de.md). This packages the editor and does not flash firmware.

## Start the editor with Python on Windows

Install Python 3.10 or later with Tk support, then in PowerShell:

```powershell
git clone https://github.com/Ben-Joel-Schoenbein/keychron-he-lighting-profiles.git
cd keychron-he-lighting-profiles
py -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[device]"
.venv\Scripts\python.exe -m he_lighting gui
```

The editor works without a keyboard. Choose **Effekt erstellen…** to design an animation, or **Neu**, set a name, effect, colour, brightness and speed, then **Profil übernehmen** before switching to another preset. Assign each HE profile using its dropdown. **JSON speichern** saves the configuration on the PC. **Auf Tastatur speichern** transfers it to compatible installed project firmware; this does not flash firmware.

USB uploads require the project's own capability handshake. Stock Keychron firmware does not implement that protocol and is rejected. `hidapi` is optional if you only want the offline editor. The custom-effect window previews RGB timelines. The main swatch only previews a built-in effect's base colour; built-in animations are not simulated.

Command-line alternatives:

```powershell
.venv\Scripts\python.exe -m he_lighting init local-profiles.json
.venv\Scripts\python.exe -m he_lighting validate local-profiles.json
.venv\Scripts\python.exe -m he_lighting devices
# Only after compatible custom firmware has been installed and hardware verified:
.venv\Scripts\python.exe -m he_lighting upload local-profiles.json --index 0
```

## Reference firmware development

The project keeps its own code separate from Keychron's repository. [`upstream.lock.json`](upstream.lock.json) fixes the official revision. `tools/upstream.py prepare` creates a disposable build workspace, applies the integration patch and copies the custom keymap there. It never deletes an existing workspace and never flashes hardware.

Inside [QMK MSYS](https://msys.qmk.fm/), from this repository's root:

```bash
python tools/check.py
python tools/upstream.py prepare --submodules
python tools/upstream.py build
```

The firmware build additionally needs QMK's Python dependencies and ARM toolchain. QMK MSYS supplies the normal Windows build environment; use the [QMK setup guide](https://docs.qmk.fm/newbs_getting_started) if dependencies are missing. Generated upstream code and binaries stay under `.work/`, which is ignored by Git.

Read [the German setup guide](docs/setup_de.md) and [hardware status](docs/hardware.md) before considering any hardware operation. This repository intentionally has no flashing command or automatic release of firmware binaries.

## Apply official firmware changes

Use a branch so that the currently tested revision remains reviewable:

```bash
git switch -c update/keychron-YYYY-MM-DD
python tools/upstream.py check
python tools/upstream.py update
python tools/upstream.py prepare --submodules
python tools/check.py
python tools/upstream.py build
git diff -- upstream.lock.json
git add upstream.lock.json
git commit -m "Update pinned Keychron firmware"
git push -u origin HEAD
```

`update` only changes the pin when the upstream branch advanced. Preparation stops if the integration patch no longer applies or upstream uses conflicting hooks. Such changes need a reviewed patch or adapter update; they are not silently resolved. If upstream did not advance, reuse your already prepared workspace or select a different `--workspace` when needed.

The **Check latest Keychron** Actions workflow tests the latest upstream in a temporary runner and leaves the repository unchanged. It can be started manually. It does not merge changes, flash a keyboard, create a scheduled task or publish binaries. See [the update workflow](docs/upstream.md).

## Behaviour and limits

- Colour/profile configuration is data, so editing it does not require recompiling. Creating a custom RGB timeline within the documented limits does not. Adding new rendering algorithms or changing firmware code does.
- Presets and HE assignments are persistent after **Save**. **Apply/preview** only changes RAM. Profile switching itself does not write the custom preset block.
- The active HE profile is read from Keychron's HE API, independently of Mac/Windows keymap layers or the profile selected for editing in Launcher.
- The short stock profile-switch indication and other stock indicators remain. The patch reapplies the assigned effect after stock code reloads global RGB settings.
- Manual RGB shortcuts or Launcher edits temporarily change the active lighting; switching HE profiles, applying a configuration or finishing the stock profile indicator reselects the assigned preset. A preset's enabled flag applies when it is activated.
- Schema 2 configuration uses 1120 bytes (schema 1 used 208) in the user EEPROM block. Reserving that space changes subsequent dynamic-keymap storage offsets: export existing keymaps/macros/settings before any hardware migration. The concrete memory layout and capacity must be checked for each board revision.
- Schema-1 JSON is imported as schema 2; device firmware must also use schema 2. Old binary EEPROM blocks are not migrated automatically. Settings written by a different firmware version may need export/import or migration. A power loss during a save can invalidate the saved block; CRC validation then loads defaults. Keep the JSON backup.
- Hardware behaviour over USB, Bluetooth and 2.4 GHz still needs testing on a compatible board. The architecture is onboard; radio support is not claimed as tested.

## Development

```bash
python -m pip install -e .
python tools/check.py
```

`check.py` runs Python configuration/client tests and compiles/runs C tests with GCC or Clang. It also compares Python/C timeline rendering and hostile valid-CRC configurations. `python tools/gui_smoke.py` exercises real Tk widgets on a desktop or virtual display; CI runs it with Xvfb. It tests Python-to-C binary compatibility, complete-transfer requirements, checksum rejection, bounds checks, profile reassignment and persistence callbacks. No keyboard is needed. A passing host test is not a hardware test.

Architecture and the configuration protocol are described in [docs/architecture.md](docs/architecture.md). Contributors and coding agents should read [AGENTS.md](AGENTS.md).

The [validation record](docs/validation.md) covers model/client tests, cross-language renderer/validator checks, a real-Tk interaction walkthrough and an ARM reference build. Physical hardware operation remains untested.

## License and attribution

GPL-2.0-or-later; see [LICENSE](LICENSE). The integration patch modifies [Keychron's QMK fork](https://github.com/Keychron/qmk_firmware), itself derived from [QMK](https://github.com/qmk/qmk_firmware). Upstream sources are downloaded at the pinned revision rather than copied into this repository. This is an independent community project, not an official Keychron release.
