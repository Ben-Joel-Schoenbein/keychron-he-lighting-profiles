"""Versioned editor/device configuration. Effect IDs belong to this project."""
from __future__ import annotations

import copy
import json
import struct
import zlib
from pathlib import Path

EFFECTS = ("solid", "breathing", "rainbow_cycle", "rainbow_horizontal",
           "rainbow_vertical", "rainbow_chevron", "reactive", "heatmap", "custom")
MAX_PROFILES, MAX_ANIMATIONS, MAX_ZONES, MAX_FRAMES = 8, 4, 4, 6
LED_COUNT, MASK_SIZE, ZONE_SIZE, ANIMATION_SIZE = 105, 14, 52, 228
ANIMATIONS_OFFSET = 208
BLOB_SIZE, SCHEMA_VERSION = 1120, 2
MAGIC = b"HELP"
TRANSITIONS = ("linear", "hold")


def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name}: expected an integer from {low} to {high}")
    return value


def byte(value, name):
    return integer(value, 0, 255, name)


def name_value(name):
    if not isinstance(name, str) or not name.strip() or len(name.encode("utf-8")) > 15 or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError("Names need 1–15 UTF-8 bytes and no control characters")
    return name


def rgb_value(rgb):
    if not isinstance(rgb, list) or len(rgb) != 3:
        raise ValueError("Colour must contain three byte values")
    for value in rgb:
        byte(value, "colour")


def migrate(config):
    """Import schema-1 JSON without inventing custom animation definitions."""
    result = copy.deepcopy(config)
    if isinstance(result, dict) and type(result.get("version")) is int and result["version"] == 1:
        result["version"] = SCHEMA_VERSION
        result["animations"] = []
    return validate(result)


def validate(config):
    if not isinstance(config, dict) or type(config.get("version")) is not int or config["version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported configuration version")
    animations = config.get("animations")
    if not isinstance(animations, list) or len(animations) > MAX_ANIMATIONS:
        raise ValueError("Use at most four custom animations")
    animation_names = []
    for animation in animations:
        if not isinstance(animation, dict):
            raise ValueError("Each animation must be an object")
        name = name_value(animation.get("name"))
        if name in animation_names:
            raise ValueError("Animation names must be unique")
        animation_names.append(name)
        duration = integer(animation.get("duration_ms"), 100, 60000, "duration_ms")
        if duration % 10 or type(animation.get("loop")) is not bool:
            raise ValueError("Duration must use 10 ms steps; loop must be true or false")
        zones = animation.get("zones")
        if not isinstance(zones, list) or not 1 <= len(zones) <= MAX_ZONES:
            raise ValueError("Each animation needs 1–4 zones")
        for zone in zones:
            if not isinstance(zone, dict):
                raise ValueError("Each zone must be an object")
            keys = zone.get("keys")
            if not isinstance(keys, list) or not keys:
                raise ValueError("Select at least one key for each zone")
            for key in keys:
                integer(key, 0, LED_COUNT-1, "key")
            if keys != sorted(set(keys)):
                raise ValueError("Zone keys must be sorted and unique")
            frames = zone.get("keyframes")
            if not isinstance(frames, list) or not 1 <= len(frames) <= MAX_FRAMES:
                raise ValueError("Each zone needs 1–6 keyframes")
            previous = -1
            for frame in frames:
                if not isinstance(frame, dict):
                    raise ValueError("Each keyframe must be an object")
                at = integer(frame.get("time_ms"), 0, duration, "time_ms")
                if at % 10 or at <= previous or (previous == -1 and at != 0):
                    raise ValueError("Keyframes start at 0, increase strictly and use 10 ms steps")
                previous = at
                rgb_value(frame.get("rgb"))
                if frame.get("transition") not in TRANSITIONS:
                    raise ValueError("Choose a linear or hold transition")
    profiles = config.get("profiles")
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= MAX_PROFILES:
        raise ValueError("Use between 1 and 8 lighting profiles")
    names = []
    for p in profiles:
        if not isinstance(p, dict):
            raise ValueError("Each profile must be an object")
        name = name_value(p.get("name"))
        if name in names:
            raise ValueError("Profile names must be unique")
        names.append(name)
        if p.get("effect") not in EFFECTS:
            raise ValueError("Unknown effect")
        rgb_value(p.get("hsv"))
        byte(p.get("brightness"), "brightness")
        byte(p.get("speed"), "speed")
        if type(p.get("enabled")) is not bool:
            raise ValueError("enabled must be true or false")
        if p["effect"] == "custom":
            if p.get("animation") not in animation_names:
                raise ValueError("A custom profile needs an existing animation")
        elif "animation" in p:
            raise ValueError("Only custom profiles may reference an animation")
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
    blob[4:6] = bytes([SCHEMA_VERSION, len(config["profiles"])])
    names = [p["name"] for p in config["profiles"]]
    animation_names = [a["name"] for a in config["animations"]]
    blob[6:9] = bytes(names.index(config["bindings"][str(i)]) for i in (1, 2, 3))
    blob[9:11] = bytes([len(animation_names), 1])  # layout 1: pinned K10 HE ISO LED map
    for i, p in enumerate(config["profiles"]):
        start = 16 + 24 * i
        name = p["name"].encode("utf-8")
        blob[start:start+len(name)] = name
        blob[start+16:start+24] = bytes([EFFECTS.index(p["effect"]), *p["hsv"],
            p["speed"], int(p["enabled"]), p["brightness"],
            animation_names.index(p["animation"]) if p["effect"] == "custom" else 0])
    for i, animation in enumerate(config["animations"]):
        start = ANIMATIONS_OFFSET + ANIMATION_SIZE * i
        name = animation["name"].encode("utf-8")
        blob[start:start+len(name)] = name
        struct.pack_into("<HBB", blob, start+16, animation["duration_ms"]//10,
                         int(animation["loop"]), len(animation["zones"]))
        for j, zone in enumerate(animation["zones"]):
            offset = start + 20 + ZONE_SIZE * j
            for key in zone["keys"]:
                blob[offset+key//8] |= 1 << (key%8)
            blob[offset+14] = len(zone["keyframes"])
            for k, frame in enumerate(zone["keyframes"]):
                struct.pack_into("<HBBBB", blob, offset+16+6*k, frame["time_ms"]//10,
                                 *frame["rgb"], TRANSITIONS.index(frame["transition"]))
    struct.pack_into("<I", blob, 12, zlib.crc32(blob[:12] + blob[16:]))
    return bytes(blob)


def decode(blob):
    if len(blob) != BLOB_SIZE or blob[:4] != MAGIC or blob[4] != SCHEMA_VERSION:
        raise ValueError("Unknown lighting configuration; schema-2 firmware is required")
    if not 1 <= blob[5] <= MAX_PROFILES or blob[9] > MAX_ANIMATIONS or blob[10:12] != b"\x01\x00":
        raise ValueError("Invalid count or keyboard layout")
    if struct.unpack_from("<I", blob, 12)[0] != zlib.crc32(blob[:12] + blob[16:]):
        raise ValueError("Configuration checksum mismatch")

    def read_name(start):
        raw = blob[start:start+16]
        if b"\0" not in raw:
            raise ValueError("Unterminated name")
        return raw.split(b"\0", 1)[0].decode("utf-8")

    animations = []
    for i in range(blob[9]):
        start = ANIMATIONS_OFFSET + ANIMATION_SIZE * i
        duration, loop, count = struct.unpack_from("<HBB", blob, start+16)
        if loop > 1 or not 1 <= count <= MAX_ZONES:
            raise ValueError("Invalid animation flags or zone count")
        zones = []
        for j in range(count):
            offset = start + 20 + ZONE_SIZE * j
            if blob[offset+13] & 0xFE or blob[offset+15] or not 1 <= blob[offset+14] <= MAX_FRAMES:
                raise ValueError("Invalid key mask or frame count")
            frames = []
            for k in range(blob[offset+14]):
                at, r, g, b, transition = struct.unpack_from("<HBBBB", blob, offset+16+6*k)
                if transition >= len(TRANSITIONS):
                    raise ValueError("Invalid transition")
                frames.append(dict(time_ms=at*10, rgb=[r, g, b], transition=TRANSITIONS[transition]))
            zones.append(dict(keys=[key for key in range(LED_COUNT) if blob[offset+key//8] & (1 << (key%8))],
                              keyframes=frames))
        animations.append(dict(name=read_name(start), duration_ms=duration*10, loop=bool(loop), zones=zones))
    profiles = []
    for i in range(blob[5]):
        start = 16 + 24 * i
        effect, h, s, v, speed, enabled, brightness, animation = blob[start+16:start+24]
        if effect >= len(EFFECTS) or enabled > 1 or (effect != 8 and animation):
            raise ValueError("Invalid effect or flags")
        p = dict(name=read_name(start), effect=EFFECTS[effect], hsv=[h, s, v],
                 speed=speed, enabled=bool(enabled), brightness=brightness)
        if effect == 8:
            if animation >= len(animations):
                raise ValueError("Invalid animation reference")
            p["animation"] = animations[animation]["name"]
        profiles.append(p)
    if any(i >= len(profiles) for i in blob[6:9]):
        raise ValueError("Invalid HE binding")
    config = validate(dict(version=SCHEMA_VERSION, profiles=profiles, animations=animations,
                    bindings={str(i+1): profiles[b]["name"] for i, b in enumerate(blob[6:9])}))
    # Reject hidden/noncanonical bytes, including unused slots and name padding.
    if encode(config) != bytes(blob):
        raise ValueError("Nonzero reserved or unused bytes")
    return config


def load(path):
    return migrate(json.loads(Path(path).read_text(encoding="utf-8")))


def save(path, config):
    validate(config)
    target = Path(path)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(target)


def new_animation(name="Eigener Effekt"):
    return dict(name=name, duration_ms=2000, loop=True, zones=[dict(keys=list(range(LED_COUNT)), keyframes=[
        dict(time_ms=0, rgb=[0, 100, 255], transition="linear"),
        dict(time_ms=1000, rgb=[0, 0, 0], transition="linear"),
        dict(time_ms=2000, rgb=[0, 100, 255], transition="linear")])])


def defaults():
    return dict(version=SCHEMA_VERSION, animations=[], profiles=[
        dict(name="Office", effect="solid", hsv=[24, 60, 255], brightness=160, speed=128, enabled=True),
        dict(name="Gaming", effect="breathing", hsv=[0, 255, 255], brightness=220, speed=160, enabled=True),
        dict(name="Rainbow", effect="rainbow_horizontal", hsv=[0, 255, 255], brightness=180, speed=90, enabled=True),
    ], bindings={"1": "Office", "2": "Gaming", "3": "Rainbow"})
