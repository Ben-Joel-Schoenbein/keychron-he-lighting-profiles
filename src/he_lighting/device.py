"""USB configuration only; effects run on the keyboard after saving.

Refuses writes unless a device answers the project's own capability handshake.
Stock firmware is not a supported upload target.
"""
from __future__ import annotations

import time

from .model import BLOB_SIZE, MAGIC, SCHEMA_VERSION, decode, encode

GROUP, INFO, READ, BEGIN, WRITE, APPLY, SAVE = 0xB0, 0, 1, 2, 3, 4, 5


class Device:
    def __init__(self, path):
        import hid  # optional hidapi dependency
        self.handle = hid.device()
        self.handle.open_path(path)
        self.sequence = 0
        try:
            info = self.exchange(INFO)
            expected = MAGIC + bytes([SCHEMA_VERSION]) + BLOB_SIZE.to_bytes(2, "little")
            if info[6:13] != expected:
                raise RuntimeError("Not a compatible HE Lighting firmware")
            self.effect_mask = int.from_bytes(info[14:16], "little")
        except Exception:
            self.close()
            raise

    @staticmethod
    def enumerate():
        import hid
        return [item for item in hid.enumerate(0x3434, 0)
                if item.get("usage_page") == 0xFF60 and item.get("usage") == 0x61]

    def close(self):
        self.handle.close()

    def exchange(self, command, offset=0, payload=b"", count=0):
        if len(payload) > 24 or not 0 <= count <= 24:
            raise ValueError("Invalid HID chunk")
        self.sequence = (self.sequence + 1) & 255
        request = bytearray(32)
        request[:6] = bytes([GROUP, command, self.sequence, offset & 255, offset >> 8, len(payload) or count])
        request[6:6+len(payload)] = payload
        if self.handle.write(bytes([0]) + request) != 33:
            raise RuntimeError("Incomplete HID write")
        deadline = time.monotonic() + 1.5
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError("Firmware response timed out; close other HID tools and retry")
            response = bytes(self.handle.read(32, max(1, round(remaining * 1000))))
            if not response:
                raise RuntimeError("Firmware response timed out")
            if len(response) == 32 and response[:3] == request[:3]:
                break
            if response[0] == 0xFF:
                raise RuntimeError("This firmware does not support HE Lighting Profiles")
        if response[30]:
            raise RuntimeError(f"Firmware rejected command (status {response[30]})")
        return response

    def download(self):
        blob = bytearray()
        for offset in range(0, BLOB_SIZE, 24):
            count = min(24, BLOB_SIZE-offset)
            blob.extend(self.exchange(READ, offset=offset, count=count)[6:6+count])
        return decode(blob)

    def upload(self, config, persist=True):
        from .model import EFFECTS
        blob = encode(config)
        for profile in config["profiles"]:
            if not self.effect_mask & (1 << EFFECTS.index(profile["effect"])):
                raise ValueError(f"Effect {profile['effect']} is not supported by this firmware")
        self.exchange(BEGIN)
        for offset in range(0, len(blob), 24):
            self.exchange(WRITE, offset=offset, payload=blob[offset:offset+24])
        self.exchange(APPLY)
        if persist:
            self.exchange(SAVE)
