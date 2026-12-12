#!/usr/bin/env python3
"""Run host tests and cross-language firmware/protocol tests without a keyboard."""
import os
import struct
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from he_lighting.model import defaults, encode, new_animation
from he_lighting.animation import sample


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
        # Feed the exact Python-rendered pixels to C: loops, endpoints, hold,
        # per-zone overlap, brightness, the last LED and long elapsed times.
        randomizer = random.Random(420)
        for case in range(8):
            animation = new_animation("Timeline")
            animation["loop"] = bool(case % 2)
            animation["zones"] = []
            for zone in range(4):
                animation["zones"].append(dict(keys=sorted(randomizer.sample(range(105), 45)), keyframes=[
                    dict(time_ms=at, rgb=[randomizer.randrange(256) for _ in range(3)],
                         transition="hold" if (case+zone+i)%3 == 0 else "linear")
                    for i, at in enumerate([0, 10, 120, 690, 1300, 2000])]))
            config = defaults()
            config["animations"] = [animation]
            for i, profile in enumerate(config["profiles"]):
                profile.update(effect="custom", animation="Timeline", brightness=[0, 123, 255][i])
            expected = directory/"animation.dat"
            data = bytearray(encode(config))
            for he in range(3):
                for elapsed in [0, 1, 9, 10, 110, 125, 500, 1299, 1999, 2000, 2001, 60000, 4294967295]:
                    pixels = sample(animation, elapsed, config["profiles"][he]["brightness"])
                    data.extend(struct.pack("<BI", he, elapsed))
                    data.extend(bytes(c for rgb in pixels for c in rgb))
            expected.write_bytes(data)
            subprocess.run([str(binary), "--animation", str(expected)], check=True)
        print("Python/C renderer parity: 312 timeline/brightness/overlap samples passed")
        # Valid-CRC hostile packets must be rejected before the renderer sees them.
        import zlib
        from he_lighting.model import decode
        corpus = bytearray()
        baseline = encode(config)
        candidates = [baseline]
        for offset in range(len(baseline)):
            changed = bytearray(baseline)
            changed[offset] ^= 0x80
            struct.pack_into("<I", changed, 12, zlib.crc32(changed[:12]+changed[16:]))
            candidates.append(bytes(changed))
        for blob in candidates:
            try:
                decode(blob)
                accepted = True
            except (ValueError, UnicodeDecodeError):
                accepted = False
            corpus.extend(blob)
            corpus.append(accepted)
        path = directory/"validation.dat"
        path.write_bytes(corpus)
        subprocess.run([str(binary), "--validate-corpus", str(path)], check=True)
        print(f"Python/C validation parity: {len(candidates)} valid-CRC configurations passed")


if __name__ == "__main__":
    main()
