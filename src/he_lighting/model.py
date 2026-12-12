"""Versioned configuration shared by the editor and the embedded firmware.

No QMK enum numbers are persisted. Effect IDs below belong to this project.
"""
from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

EFFECTS = ("solid", "breathing", "rainbow_cycle", "rainbow_horizontal",
           "rainbow_vertical", "rainbow_chevron", "reactive", "heatmap")
MAX_PROFILES = 8
BLOB_SIZE = 208
MAGIC = b"HELP"
SCHEMA_VERSION = 1


def byte(value, name):
    if type(value) is not int or not 0 <= value <= 255:
        raise ValueError(f"{name} must be an integer from 0 to 255")
    return value


def validate(config):
    if not isinstance(config, dict) or type(config.get("version")) is not int or config["version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported configuration version")
    profiles = config.get("profiles")
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= MAX_PROFILES:
        raise ValueError("Use between 1 and 8 lighting profiles")
    names = []
    for p in profiles:
        if not isinstance(p, dict):
            raise ValueError("Each profile must be an object")
        name = p.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.encode("utf-8")) > 15 or any(ord(c) < 32 for c in name):
            raise ValueError("Profile names need 1–15 UTF-8 bytes and no control characters")
        if name in names:
            raise ValueError("Profile names must be unique")
        names.append(name)
        if p.get("effect") not in EFFECTS:
            raise ValueError("Unknown effect")
        hsv = p.get("hsv")
        if not isinstance(hsv, list) or len(hsv) != 3:
            raise ValueError("hsv must contain three byte values")
        for value in hsv:
            byte(value, "HSV")
        byte(p.get("brightness"), "brightness")
        byte(p.get("speed"), "speed")
        if type(p.get("enabled")) is not bool:
            raise ValueError("enabled must be true or false")
    bindings = config.get("bindings")
    if not isinstance(bindings, dict) or set(bindings) != {"1", "2", "3"}:
        raise ValueError("Assign exactly HE profiles 1, 2 and 3")
    if any(name not in names for name in bindings.values()):
        raise ValueError("Every HE binding must reference an existing lighting profile")
    return config


def encode(config):
    validate(config)
    blob = bytearray(BLOB_SIZE)
    blob[:4] = MAGIC
    blob[4] = SCHEMA_VERSION
    blob[5] = len(config["profiles"])
    names = [p["name"] for p in config["profiles"]]
    blob[6:9] = bytes(names.index(config["bindings"][str(i)]) for i in (1, 2, 3))
    for i, p in enumerate(config["profiles"]):
        start = 16 + 24 * i
        name = p["name"].encode("utf-8")
        blob[start:start+len(name)] = name
        blob[start+16:start+23] = bytes([EFFECTS.index(p["effect"]), *p["hsv"],
                                         p["speed"], int(p["enabled"]), p["brightness"]])
    struct.pack_into("<I", blob, 12, zlib.crc32(blob[:12] + blob[16:]))
    return bytes(blob)


def decode(blob):
    if len(blob) != BLOB_SIZE or blob[:4] != MAGIC or blob[4] != SCHEMA_VERSION:
        raise ValueError("Unknown lighting configuration")
    if not 1 <= blob[5] <= MAX_PROFILES:
        raise ValueError("Invalid profile count")
    if blob[9:12] != bytes(3):
        raise ValueError("Nonzero reserved header bytes")
    if struct.unpack_from("<I", blob, 12)[0] != zlib.crc32(blob[:12] + blob[16:]):
        raise ValueError("Configuration checksum mismatch")
    profiles = []
    for i in range(blob[5]):
        start = 16 + 24 * i
        name_bytes = blob[start:start+16]
        if b"\0" not in name_bytes:
            raise ValueError("Invalid profile name")
        name = name_bytes.split(b"\0", 1)[0].decode("utf-8")
        effect, h, s, v, speed, enabled, brightness = blob[start+16:start+23]
        if effect >= len(EFFECTS) or enabled > 1 or blob[start+23] != 0:
            raise ValueError("Invalid effect or flags")
        profiles.append(dict(name=name, effect=EFFECTS[effect], hsv=[h, s, v],
                             speed=speed, enabled=bool(enabled), brightness=brightness))
    if any(i >= len(profiles) for i in blob[6:9]):
        raise ValueError("Invalid HE binding")
    return validate(dict(version=1, profiles=profiles,
                         bindings={str(i+1): profiles[b]["name"] for i, b in enumerate(blob[6:9])}))


def load(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))


def save(path, config):
    validate(config)
    target = Path(path)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(target)


def defaults():
    return dict(version=1, profiles=[
        dict(name="Office", effect="solid", hsv=[24, 60, 255], brightness=160, speed=128, enabled=True),
        dict(name="Gaming", effect="breathing", hsv=[0, 255, 255], brightness=220, speed=160, enabled=True),
        dict(name="Rainbow", effect="rainbow_horizontal", hsv=[0, 255, 255], brightness=180, speed=90, enabled=True),
    ], bindings={"1": "Office", "2": "Gaming", "3": "Rainbow"})
