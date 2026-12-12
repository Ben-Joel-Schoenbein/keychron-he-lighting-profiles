# Hardware support and validation

**No board is hardware-validated by this project yet.** The current reference is `keychron/k10_he/iso` at the commit in `upstream.lock.json`. The user's K10 HE has German ISO layout and Keychron Ultra-Fast-family switches. The matching source/PCB revision for that variant is still unconfirmed.

The published reference ISO definition uses vendor `0x3434`, product `0x0EA1`. Those identifiers are evidence about the source target, not a compatibility guarantee for another board. Do not change a PID to make an unrelated build appear compatible.

Before a supported hardware release, record:

- exact product/SKU, PCB/sensor revision and switch family;
- full stock Launcher name, installed version/build date and wired USB IDs;
- official source/commit and build target confirmed for that hardware;
- matching original firmware and the documented recovery/bootloader method;
- checked EEPROM capacity/offsets and firmware image size;
- normal keys, keymap/macros, calibration and HE/rapid-trigger behaviour;
- all preset assignments, animation changes, LED off/on, idle and wake;
- persistence across reset/power loss, USB, Bluetooth and 2.4 GHz;
- continued operation without a PC app and the effect of Launcher/manual RGB edits.

Export keymaps, macros and HE settings before changing persistent-storage layout. The added user block can shift VIA keymap/macro addresses. The extension's own data has a schema and CRC; invalid or interrupted saved data loads defaults, but that does not migrate unrelated stock settings.

The firmware adapter renders locally and does not change the radio firmware. The editor currently configures via USB only. The repository does not include a flashing tool, a validated binary or a claim that radio behaviour has been tested.

Reference sources:

- [Official K10 HE product page](https://www.keychron.com/products/keychron-k10-he-wireless-magnetic-switch-keyboard)
- [Official QMK fork](https://github.com/Keychron/qmk_firmware)
- [K10 HE source/readme](https://github.com/Keychron/qmk_firmware/tree/2025q3/keyboards/keychron/k10_he)
