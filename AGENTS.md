# Project working notes

- Product goal: editable named lighting presets with built-in effects and reusable custom RGB timelines, stored on the keyboard and assigned to HE profiles 1–3. The editor configures over USB; runtime rendering must not depend on a PC app.
- Preserve the separation between `firmware/`, the Python editor/client, the integration patch and `upstream.lock.json`. Do not vendor the full upstream tree or generated binaries.
- `hardware_verified` is false. Do not mark the Ultra-Fast ISO board supported based on a successful build or VID/PID alone. Record concrete hardware/firmware and test evidence in `docs/hardware.md` before changing this status.
- The project has no flashing feature. Hardware flashing requires the exact supported board source, a recovery firmware and the user's hardware-side actions.
- Keep stable project effect IDs separate from QMK enum numbers. Version any change to the binary format and document migration.
- Keep Launcher/VIA dispatch intact; do not replace `raw_hid_receive` wholesale. Reapply the active preset after Keychron's indicator restores global RGB settings.
- Reserve persistent storage without overlapping existing HE, RGB, calibration, keymap or macro data. Treat layout changes as migrations.
- Validate all packet lengths, offsets, configuration fields, transaction completeness and CRC before applying configuration. Write EEPROM only on an explicit Save operation.
- Run `python tools/check.py` for model/protocol/core changes. Run a reference ARM build after adapter, hook or upstream changes. Test the GUI manually when its interactions change; label any untested behaviour clearly.
- Upstream updates must leave conflicts visible and preserve the previous pinned revision in Git history. Do not silently drop local functionality to make a patch apply.
