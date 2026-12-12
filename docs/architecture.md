# Onboard profiles, custom timelines and configuration protocol

## Runtime

The Python editor owns JSON import/export, the reusable animation library and the visual keyboard/timeline interaction. USB Raw HID configures already-installed compatible firmware. No PC process is needed for rendering after a persistent Save.

`he_lighting_core.c` owns validated configuration bytes, a separate staging buffer, and a portable RGB timeline renderer. Its integer interpolation is mirrored by `animation.py` and compared on the host. `he_lighting_qmk.c` reads the real HE index using `profile_get_current_index()`. It activates a preset and resets its animation clock only on an HE change or a dirty notification; it does not restart animations on every scan.

For built-ins, the adapter selects existing QMK RGB Matrix effects. For custom timelines it selects the solid background and draws the complete timeline in `rgb_matrix_indicators_user`, inside the RGB engine, before Keychron's stock indicators. It returns true so stock lock, profile and wireless indications retain priority. RGB disable, idle shutdown and suspend still use the QMK renderer path. These interactions and wireless power behaviour need hardware testing.

Keychron's profile indication reloads the global RGB configuration after blinking. The integration patch marks lighting dirty then; housekeeping reapplies the assigned preset. The other patch hook routes only project command `0xB0`; Launcher/VIA dispatch remains in place. Manual RGB controls are temporary overrides until the next preset activation. Custom rendering is skipped when a different RGB mode is selected.

The keyboard geometry and LED IDs come from the pinned official K10 HE ISO source, with German physical labels. `prepare` checks a fingerprint of that geometry and matrix-to-LED map, and stops if upstream changes it. This check is not hardware identification.

## Schema 2 (1120 bytes)

All multi-byte values are little-endian. Effect IDs belong to this project, not QMK enums. Every unused/reserved byte and name padding byte is zero. Names are unique within their respective profile/animation collection, NUL-terminated UTF-8 of at most 15 bytes, with no ASCII control characters.

| Offset | Size | Meaning |
| --- | --- | --- |
| 0 | 4 | ASCII `HELP` |
| 4 | 1 | Schema = 2 |
| 5 | 1 | Active preset count, 1–8 |
| 6 | 3 | Preset indices for HE 1/2/3, zero-based |
| 9 | 1 | Active animation count, 0–4 |
| 10 | 1 | Layout ID = 1: reviewed K10 HE ISO map |
| 11 | 1 | Reserved, zero |
| 12 | 4 | CRC-32 of bytes 0–11 followed by 16–1119 |
| 16 | 192 | Eight preset slots, 24 bytes each |
| 208 | 912 | Four animation slots, 228 bytes each |

Preset: name[16], effect, hue, saturation, colour value, speed, enabled, brightness, animation index. For built-ins the animation index is zero. Built-in effective value is `colour_value * brightness / 255` using rounded integer division. Custom profiles use the referenced animation's RGB colours/times, their own brightness and enabled flag; their HSV and built-in speed fields have no rendering effect.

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
| 8 | custom | Portable timeline player, RGB user indicator |

Animation: name[16], duration uint16 in 10 ms ticks (10–6000), loop byte (0/1), active zone count (1–4), then four 52-byte zones.

Zone: 14-byte key mask (bits 0–104; remaining bits zero), active keyframe count (1–6), reserved zero byte, then six 6-byte keyframes. A zone must select at least one key.

Keyframe: time uint16 in 10 ms ticks, red, green, blue, transition byte (0 linear, 1 hold). The first time is zero, later times strictly increase within the duration. Transition belongs to the left keyframe and describes the segment leading to the next one. After the last keyframe its RGB value holds until the animation ends. Looping uses `elapsed_ticks % duration`; one-shot playback clamps to the duration. Zones render in order, overwriting any earlier zone on shared keys. Uncovered LEDs are black. Each output channel is scaled by preset brightness. There is no alpha/additive blending or custom code interpreter.

Creating RGB timelines within these limits only changes configuration data. New primitives, keyboard maps or storage limits require new firmware. The MCU elapsed timer wraps after about 49 days of continuous uptime; a custom timeline's phase can restart at that point.

## Migration

Schema-1 JSON imports as schema 2 with an empty animation library. Existing preset names, fields and bindings are retained. Saving emits schema 2. Unknown versions are rejected; the current client refuses schema-1 firmware during INFO, before BEGIN or WRITE.

The persistent user block grows from 208 to 1120 bytes and uses version `0x484c0002`. Existing binary schema-1 user data is not automatically relocated or imported. Export the configuration and stock keymaps/macros/HE settings before a reviewed hardware migration. The expanded user reservation shifts subsequent VIA addresses; invalid version/CRC loads defaults, which does not migrate unrelated stock settings.

## Raw HID protocol

Reports are exactly 32 bytes, excluding the host HID report-ID prefix. Host writes prepend report ID 0. Usage page is `0xFF60`, usage `0x61`. The client enumerates vendor `0x3434`, then requires the project's own compatible INFO response before any configuration write.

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

Commands: INFO 0; READ 1; BEGIN 2; WRITE 3; APPLY 4; SAVE 5. INFO returns magic at 6–9, schema at 10, blob size at 11–12, maximum preset count at 13, and effect mask at 14–15 (`0x01ff` for IDs 0–8). Requests echo group, command and sequence. A different target requires a reviewed effect map/capability mask.

BEGIN clears staging and its received-byte bitmap. WRITE checks lengths and bounds. APPLY requires every byte, validates CRC, names, references, masks, counts, times, transitions and reserved bytes, then replaces RAM configuration as one operation. Incomplete/invalid transfers leave active configuration unchanged. SAVE explicitly persists the active bytes; APPLY and HE switching do not write the custom block.

Status: 0 success; 1 unknown command; 2 bounds; 3 missing/incomplete transaction; 4 invalid configuration; 5 persistence failure. The client ignores unrelated notifications until a matching reply or timeout.

Persistence uses QMK's user data block, not hardcoded calibration/RGB offsets. Board-specific capacity and migration review remain necessary. Saves are not power-loss atomic across the whole block: invalid CRC on boot falls back to defaults. Keep a JSON backup. The protocol is absent from official Keychron firmware; command-number conflicts must be reviewed on upstream updates.
