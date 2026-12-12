# Validation record

Date: 2026-12-12. This records development checks, not a supported hardware release.

| Check | Result |
| --- | --- |
| Python model and USB-client tests | 9 tests passed |
| Native C core tests | Passed with strict GCC warnings |
| Python-to-C configuration compatibility | Passed |
| Truncated transfer, CRC, bounds and persistence checks | Passed |
| Integration patch on pinned Keychron source | Applies cleanly |
| Generated reference workspace | Prepared successfully |
| Full ISO ARM reference firmware build | Passed, including link and DFU suffix packaging |
| Python syntax compilation | Passed |
| Workflow YAML parsing | Passed locally; hosted workflow execution not yet verified |
| GUI visual/interactions test | Not performed |
| USB transfer to a physical keyboard | Not performed |
| K10 HE ISO Ultra-Fast compatibility | Unconfirmed |
| Bluetooth / 2.4 GHz / power-cycle behaviour | Not tested on hardware |

Build source: official Keychron commit `57e682caa0a821e6de1b589e6f983f266151ab02`, reference target `keychron/k10_he/iso`, keymap `he_lighting`. Compiler: Arm GNU Toolchain 14.2.Rel1 (`arm-none-eabi-gcc` 14.2.1). Python build CLI: QMK 1.2.0. Packaging utility: dfu-suffix 0.11. The generated reference binary is not included in the repository or source archive.

The upstream code emits its existing `VIA_INSECURE` build note. This project preserves the upstream VIA/Launcher configuration; the successful reference build is not a security audit. It also does not establish that the source matches a newer board revision.

Hardware support must be established separately using the evidence in [hardware.md](hardware.md). In particular, a successful build must not be used to mark the Ultra-Fast board verified.
