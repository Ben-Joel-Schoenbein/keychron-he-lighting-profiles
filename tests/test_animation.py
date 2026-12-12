import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from he_lighting.animation import sample
from he_lighting.keyboard import GROUPS, KEYS
from he_lighting.model import (ANIMATIONS_OFFSET, defaults, decode, encode, load,
                               migrate, new_animation, validate)


def custom_config():
    config = defaults()
    config['animations'] = [new_animation('Puls')]
    config['profiles'][0].update(effect='custom', animation='Puls', brightness=173)
    return config


class AnimationTests(unittest.TestCase):
    def test_roundtrip_reusable_and_legacy_import(self):
        config = custom_config()
        config['profiles'][1].update(effect='custom', animation='Puls')
        self.assertEqual(config, decode(encode(config)))
        legacy = defaults()
        legacy['version'] = 1
        del legacy['animations']
        before = copy.deepcopy(legacy)
        self.assertEqual(migrate(legacy), defaults())
        self.assertEqual(legacy, before)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'old.json'
            path.write_text(json.dumps(legacy))
            self.assertEqual(load(path), defaults())

    def test_linear_hold_loop_endpoint_and_overlay(self):
        animation = new_animation('Test')
        animation['zones'][0] = dict(keys=[0, 104], keyframes=[
            dict(time_ms=0, rgb=[255, 0, 0], transition='linear'),
            dict(time_ms=1000, rgb=[0, 0, 255], transition='hold'),
            dict(time_ms=2000, rgb=[0, 255, 0], transition='linear')])
        self.assertEqual(sample(animation, 500)[0], (128, 0, 128))
        self.assertEqual(sample(animation, 1500)[0], (0, 0, 255))
        self.assertEqual(sample(animation, 2000)[0], (255, 0, 0))
        self.assertEqual(sample(animation, 0)[1], (0, 0, 0))
        animation['loop'] = False
        self.assertEqual(sample(animation, 99999)[0], (0, 255, 0))
        animation['zones'].append(dict(keys=[104], keyframes=[
            dict(time_ms=0, rgb=[30, 60, 90], transition='linear')]))
        self.assertEqual(sample(animation, 500, 128)[104], (15, 30, 45))

    def test_reject_invalid_timeline_masks_and_references(self):
        changes = [
            lambda c: c['animations'][0].update(duration_ms=111),
            lambda c: c['animations'][0].update(loop=1),
            lambda c: c['animations'][0]['zones'][0].update(keys=[]),
            lambda c: c['animations'][0]['zones'][0].update(keys=[105]),
            lambda c: c['animations'][0]['zones'][0].update(keys=[1, 1]),
            lambda c: c['animations'][0]['zones'][0]['keyframes'][0].update(time_ms=10),
            lambda c: c['animations'][0]['zones'][0]['keyframes'][1].update(time_ms=0),
            lambda c: c['animations'][0]['zones'][0]['keyframes'][0].update(transition='script'),
            lambda c: c['animations'][0]['zones'][0]['keyframes'][0].update(rgb=[0, 256, 0]),
            lambda c: c['profiles'][0].update(animation='missing'),
        ]
        for change in changes:
            config = custom_config()
            change(config)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(config)

    def test_reject_reserved_bytes_with_valid_crc(self):
        for offset, value in [(10, 2), (ANIMATIONS_OFFSET+20+13, 2),
                              (ANIMATIONS_OFFSET+20+15, 1), (ANIMATIONS_OFFSET+20+16+5, 2),
                              (ANIMATIONS_OFFSET+228, 1)]:
            blob = bytearray(encode(custom_config()))
            blob[offset] = value
            struct.pack_into('<I', blob, 12, zlib.crc32(blob[:12]+blob[16:]))
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                decode(blob)

    def test_full_capacity(self):
        config = custom_config()
        base = new_animation()
        zone = base['zones'][0]
        zone['keyframes'] = [dict(time_ms=i*100, rgb=[i*30, 20, 200], transition='linear') for i in range(6)]
        base['zones'] = [copy.deepcopy(zone) for _ in range(4)]
        config['animations'] = [dict(copy.deepcopy(base), name=f'Effekt {i}') for i in range(4)]
        config['profiles'] = [dict(config['profiles'][0], name=f'Profil {i}', animation=f'Effekt {i%4}') for i in range(8)]
        config['bindings'] = {'1': 'Profil 7', '2': 'Profil 2', '3': 'Profil 5'}
        self.assertEqual(decode(encode(config)), config)

    def test_physical_iso_led_positions(self):
        self.assertEqual(sorted(k['id'] for k in KEYS), list(range(105)))
        self.assertEqual(GROUPS['WASD'], [39, 59, 60, 61])
        self.assertEqual(next(k['id'] for k in KEYS if k['matrix'] == [2, 13]), 50)
        self.assertEqual(len(GROUPS['Nummernblock']), 17)


if __name__ == '__main__':
    unittest.main()
