#!/usr/bin/env python3
"""Run host tests and cross-language firmware/protocol tests without a keyboard."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from he_lighting.model import defaults, encode


def main():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, env=env, check=True)
    compiler = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not compiler:
        raise SystemExit("C compiler missing; install GCC/Clang or run inside QMK MSYS")
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        config = defaults()
        config["bindings"]["1"] = "Rainbow"
        fixture = directory / "config.dat"
        fixture.write_bytes(encode(config))
        binary = directory / ("firmware-tests.exe" if os.name == "nt" else "firmware-tests")
        subprocess.run([compiler, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-Ifirmware",
                        "firmware/he_lighting_core.c", "tests/test_firmware.c", "-o", str(binary)], cwd=ROOT, check=True)
        subprocess.run([str(binary), str(fixture)], check=True)


if __name__ == "__main__":
    main()
