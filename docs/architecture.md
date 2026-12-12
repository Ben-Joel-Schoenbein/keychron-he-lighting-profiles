# Onboard profiles and configuration protocol

## Runtime

The Python editor owns the user interaction and JSON import/export. It uses USB Raw HID to configure an already-installed compatible project firmware. It is not required for rendering after a persistent Save.

`he_lighting_core.c` owns validated configuration bytes and a separate staging buffer. It has no QMK dependency and is tested with a native C compiler. `he_lighting_qmk.c` adapts its values to EEPROM and existing QMK RGB Matrix effects. It reads `profile_get_current_index()` and applies a preset only after an HE change or a dirty notification; it does not restart animations on every scan.

Keychron's profile indication reloads the global RGB configuration after blinking. The integration patch marks the lighting state dirty at that point. On the next housekeeping task the assigned preset is reapplied. The other patch hook routes only project command `0xB0` into the extension; the existing Launcher/VIA dispatcher continues to handle other commands.

Manual RGB controls are temporary overrides until the next preset activation. Preset activation selects the stored enabled/disabled state. The RGB engine retains responsibility for sleep/idle behaviour. These interactions still require hardware testing.

## Configuration schema 1 (208 bytes)

All multi-byte fields below are little-endian. Project effect IDs are stable and independent from QMK's enum values.

| Offset | Size | Meaning |
| --- | --- | --- |
| 0 | 4 | ASCII `HELP` |
| 4 | 1 | Schema version, currently 1 |
| 5 | 1 | Number of active presets, 1–8 |
| 6 | 3 | Preset index assigned to HE 1, 2 and 3; zero-based |
| 9 | 3 | Reserved, zero |
| 12 | 4 | CRC-32 of bytes 0–11 followed by bytes 16–207 |
| 16 | 192 | Eight slots of 24 bytes each |

Each slot stores a NUL-terminated 16-byte name (15 UTF-8 bytes maximum), effect ID, hue, saturation, colour value, speed, enabled byte, separate brightness byte, and a reserved zero byte. Only slots below the active count are interpreted. Effective output value is `colour_value * brightness / 255`.

| Effect ID | Name | QMK adapter |
| --- | --- | --- |
| 0 | solid | SOLID_COLOR |
| 1 | breathing | BREATHING |
| 2 | rainbow_cycle | CYCLE_ALL |
| 3 | rainbow_horizontal | CYCLE_LEFT_RIGHT |
| 4 | rainbow_vertical | CYCLE_UP_DOWN |
| 5 | rainbow_chevron | RAINBOW_MOVING_CHEVRON |
| 6 | reactive | SOLID_REACTIVE_SIMPLE |
| 7 | heatmap | TYPING_HEATMAP |

The reference target enables these eight effects. A different target needs a reviewed effect map/capability mask; silently translating unavailable effects is not supported.

## Raw HID protocol

Reports are exactly 32 bytes, excluding the host HID report-ID prefix. USB writes prepend report ID 0. The Raw HID interface uses QMK's usage page `0xFF60`, usage `0x61`. The host enumerates Keychron vendor `0x3434` and then checks the project's own INFO response before any write.

| Byte | Meaning |
| --- | --- |
| 0 | Project group `0xB0` |
| 1 | Command |
| 2 | Host sequence, echoed |
| 3–4 | Configuration offset |
| 5 | Chunk length, max. 24 |
| 6–29 | Payload |
| 30 | Response status |
| 31 | Reserved |

Commands: INFO 0; READ 1; BEGIN 2; WRITE 3; APPLY 4; SAVE 5. INFO returns magic at bytes 6–9, schema at 10, blob size at 11–12, maximum preset count at 13, and effect mask at 14–15. All commands echo group, command and sequence.

BEGIN clears staging and its received-byte bitmap. WRITE checks length and bounds. APPLY requires every byte to have been received, validates the configuration/CRC, and replaces the RAM configuration as one operation. An incomplete or invalid transfer leaves the active configuration unchanged. SAVE explicitly writes the active bytes to the persistent user block; APPLY and HE switching do not write that block.

Status: 0 success; 1 unknown command; 2 invalid bounds; 3 missing/incomplete transaction; 4 invalid configuration; 5 persistence failure. The client ignores unrelated asynchronous notifications while waiting for its matching reply and times out instead of assuming success.

Persistence uses QMK's user data block, not hardcoded offsets into existing calibration or RGB data. That reservation shifts subsequent storage and needs board-specific capacity/migration review. Writes are not power-loss atomic across the whole block: CRC failure on boot falls back to defaults. A JSON backup is therefore part of the workflow.

The project command number must be checked for conflicts when upstream changes. This protocol is not implemented by official Keychron firmware. New format versions require a documented migration; unknown versions are rejected.
