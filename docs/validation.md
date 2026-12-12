# Validation record

Date: 2026-12-12. These are development checks, not a supported hardware release.

| Check | Result |
| --- | --- |
| Python model, timeline and USB-client tests | 17 passed |
| Native C core/protocol tests, strict compiler warnings | Passed |
| Python/C renderer parity | 312 samples passed: loop/one-shot, transitions, overlap, brightness and long elapsed times |
| Python/C validator parity | 1121 valid-CRC configurations passed |
| Full-capacity JSON/binary roundtrip | Passed: 8 profiles, 4 effects, 4 zones × 6 frames |
| Schema-1 JSON import and old-device rejection | Passed |
| Integration patch and ISO geometry/LED fingerprint | Passed on pinned source |
| Full ISO ARM reference firmware build | Passed, including link and DFU suffix packaging |
| Real Tk interaction walkthrough on virtual display | Passed: selection, zones, frames, preview, profile binding, rename, cancel and JSON roundtrip |
| GUI screenshot inspection | Performed locally |
| Hosted CI for this change | Pending publication; local equivalents passed |
| USB transfer to a physical keyboard | Not performed |
| K10 HE ISO Silent/Ultra-Fast compatibility | Unconfirmed |
| Bluetooth / 2.4 GHz / power-cycle behaviour | Not tested on hardware |

Run `python tools/check.py` for model/client/native tests. Run `python tools/gui_smoke.py` on a graphical desktop, or `xvfb-run -a python tools/gui_smoke.py` on Linux with Xvfb. Optional screenshots require Pillow. These tests use real Tk widgets but do not establish Windows DPI/theme behaviour or hardware correctness.

Build source: official Keychron commit `57e682caa0a821e6de1b589e6f983f266151ab02`, reference target `keychron/k10_he/iso`, keymap `he_lighting`. Compiler: Arm GNU Toolchain 14.2.Rel1 (`arm-none-eabi-gcc` 14.2.1). Build CLI: QMK 1.2.0. Packaging utility: dfu-suffix 0.11. The schema-2 reference binary is not published.

Upstream emits its existing `VIA_INSECURE` note. The project preserves the upstream VIA/Launcher configuration; the successful reference build is not a security audit or confirmation of a newer board revision. Hardware support requires the separate evidence in [hardware.md](hardware.md).
