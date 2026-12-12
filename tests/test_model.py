import copy
import struct
import unittest
import zlib

from he_lighting.model import BLOB_SIZE, defaults, encode, decode, validate


class ConfigTests(unittest.TestCase):
    def test_roundtrip(self):
        config = defaults()
        self.assertEqual(len(encode(config)), BLOB_SIZE)
        self.assertEqual(decode(encode(config)), config)

    def test_reassignment_and_effect(self):
        config = defaults()
        config["bindings"]["1"] = "Rainbow"
        config["profiles"][2]["effect"] = "reactive"
        self.assertEqual(decode(encode(config)), config)

    def test_dangling_binding_and_duplicate_names(self):
        for change in (lambda c: c["bindings"].update({"1": "Missing"}),
                       lambda c: c["profiles"][1].update(name="Office")):
            config = defaults()
            change(config)
            with self.assertRaises(ValueError):
                validate(config)

    def test_invalid_values(self):
        for key, value in (("brightness", 256), ("speed", -1), ("enabled", 1),
                           ("name", "x"*16), ("effect", "made_up"), ("hsv", [True, 1, 2])):
            config = defaults()
            config["profiles"][0][key] = value
            with self.assertRaises(ValueError):
                validate(config)

    def test_corruption_and_bad_binding(self):
        blob = bytearray(encode(defaults()))
        blob[-1] ^= 1
        with self.assertRaises(ValueError):
            decode(blob)
        blob = bytearray(encode(defaults()))
        blob[6] = 8
        struct.pack_into("<I", blob, 12, zlib.crc32(blob[:12]+blob[16:]))
        with self.assertRaises(ValueError):
            decode(blob)


if __name__ == "__main__":
    unittest.main()
