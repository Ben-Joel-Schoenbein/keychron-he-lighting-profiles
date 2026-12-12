import sys
import types
import unittest
from unittest.mock import patch

from he_lighting.device import Device, GROUP, INFO, READ
from he_lighting.model import BLOB_SIZE, SCHEMA_VERSION, defaults, encode


class FakeHandle:
    def __init__(self, mode="compatible"):
        self.mode, self.writes, self.closed, self.notifications = mode, [], False, False

    def open_path(self, path):
        self.path = path

    def close(self):
        self.closed = True

    def write(self, data):
        self.writes.append(data)
        return len(data)

    def read(self, size, timeout):
        if self.notifications:
            self.notifications = False
            return bytes([0xA3]) + bytes(31)
        request = self.writes[-1]
        if self.mode == "stock":
            return bytes([0xFF]) + bytes(31)
        response = bytearray(request[1:])
        if response[1] == INFO:
            response[6:16] = b"HELP" + bytes([SCHEMA_VERSION]) + BLOB_SIZE.to_bytes(2, "little") + bytes([8, 255, 1])
            if self.mode == "old-schema":
                response[10] = 1
            if self.mode == "unsupported-effect":
                response[14] = 1
        elif response[1] == READ:
            offset = response[3] | (response[4] << 8)
            response[6:6+response[5]] = encode(defaults())[offset:offset+response[5]]
        return bytes(response)


class DeviceTests(unittest.TestCase):
    def device(self, mode="compatible"):
        handle = FakeHandle(mode)
        module = types.SimpleNamespace(device=lambda: handle)
        return handle, module

    def test_stock_firmware_rejected_before_writes(self):
        handle, module = self.device("stock")
        with patch.dict(sys.modules, {"hid": module}):
            with self.assertRaises(RuntimeError):
                Device(b"fake")
        self.assertTrue(handle.closed)
        self.assertEqual(len(handle.writes), 1)
        self.assertEqual(handle.writes[0][1:3], bytes([GROUP, INFO]))

    def test_download_framing_and_notification_filter(self):
        handle, module = self.device()
        with patch.dict(sys.modules, {"hid": module}):
            device = Device(b"fake")
            handle.notifications = True
            self.assertEqual(device.download(), defaults())
            self.assertTrue(all(len(frame) == 33 and frame[0] == 0 for frame in handle.writes))
            device.close()

    def test_unsupported_effect_does_not_begin_transaction(self):
        handle, module = self.device("unsupported-effect")
        with patch.dict(sys.modules, {"hid": module}):
            device = Device(b"fake")
            with self.assertRaises(ValueError):
                device.upload(defaults())
            self.assertEqual(len(handle.writes), 1)
            device.close()

    def test_old_schema_rejected_before_transfer(self):
        handle, module = self.device("old-schema")
        with patch.dict(sys.modules, {"hid": module}):
            with self.assertRaises(RuntimeError):
                Device(b"fake")
        self.assertTrue(handle.closed)
        self.assertEqual(len(handle.writes), 1)

    def test_custom_upload_transfers_and_persists_all_bytes(self):
        from he_lighting.model import new_animation
        config = defaults()
        config["animations"] = [new_animation("Custom")]
        config["profiles"][0].update(effect="custom", animation="Custom")
        handle, module = self.device()
        with patch.dict(sys.modules, {"hid": module}):
            device = Device(b"fake")
            device.upload(config)
            frames = [frame[1:] for frame in handle.writes if frame[2] == 3]
            blob = b"".join(frame[6:6+frame[5]] for frame in frames)
            self.assertEqual(blob, encode(config))
            self.assertEqual(handle.writes[-1][2], 5)
            device.close()

    def test_preview_does_not_save(self):
        handle, module = self.device()
        with patch.dict(sys.modules, {"hid": module}):
            device = Device(b"fake")
            device.upload(defaults(), persist=False)
            commands = [frame[2] for frame in handle.writes]
            self.assertIn(4, commands)
            self.assertNotIn(5, commands)
            device.close()


if __name__ == "__main__":
    unittest.main()
