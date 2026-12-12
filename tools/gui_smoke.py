#!/usr/bin/env python3
"""Exercise real Tk widgets on a desktop or virtual display; no USB device needed."""
import argparse
import copy
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from he_lighting.gui import Editor, LABELS
from he_lighting.effect_editor import EffectEditor
from he_lighting.keyboard import GROUPS
from he_lighting.model import decode, encode, load, new_animation, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshot', type=Path, help='Optional screenshot; requires Pillow')
    args = parser.parse_args()
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *error: errors.append(error)
    with tempfile.TemporaryDirectory() as tmp:
        editor = Editor(root, Path(tmp)/'profiles.json')
        root.update()
        candidate = copy.deepcopy(editor.config)
        candidate['animations'] = [new_animation('Gaming')]
        dialog = EffectEditor(root, candidate, 0, editor.accept_animations)
        root.update()
        # A real Treeview selection must preserve pending colour edits.
        dialog.colour.set('#123456')
        dialog.frames.selection_set('1');root.update()
        assert dialog.animation['zones'][0]['keyframes'][0]['rgb'] == [18, 52, 86]
        dialog.frames.selection_set('0');root.update()
        dialog.colour.set('#0064ff');assert dialog.apply_frame()
        dialog.choose_group('Alle')
        dialog.add_zone()
        dialog.choose_group('WASD')
        dialog.colour.set('#ff0000')
        dialog.transition.set('Halten')
        assert dialog.apply_frame()
        dialog.add_frame()
        dialog.at.set('1000')
        dialog.colour.set('#ffff00')
        assert dialog.apply_frame()
        dialog.frame_index = 0
        dialog.show_frame()
        dialog.scrub('500')
        assert dialog.keyboard.pixels[39] == (255, 0, 0)
        dialog.scrub('1500')
        assert dialog.keyboard.pixels[39] == (255, 255, 0)
        dialog.play(); root.update(); dialog.stop()
        dialog.reset()
        assert dialog.elapsed == 0
        dialog.move_zone(-1)
        assert dialog.zone_index == 0
        dialog.move_zone(1)
        assert dialog.zone_index == 1
        dialog.set_keys(GROUPS['WASD']+[104])
        dialog.toggle_key(104)
        assert dialog.zone['keys'] == GROUPS['WASD']
        dialog.name.set('Gaming Puls')
        if args.screenshot:
            root.update()
            from PIL import ImageGrab
            ImageGrab.grab().save(args.screenshot)
        # Footer and playback controls must stay within the visible window.
        for widget in (dialog.play_button,):
            bottom = widget.winfo_rooty()+widget.winfo_height()
            assert bottom <= dialog.window.winfo_rooty()+dialog.window.winfo_height()
        dialog.commit(); root.update()
        assert len(editor.config['animations']) == 1
        assert editor.config['animations'][0]['name'] == 'Gaming Puls'
        editor.effect.set(LABELS[-1]);editor.animation.set('Gaming Puls')
        editor.effect_changed()
        assert editor.apply()
        assert editor.config['profiles'][0]['animation'] == 'Gaming Puls'
        editor.bindings[1].set('Office')
        assert editor.apply()
        assert editor.config['bindings']['2'] == 'Office'
        save(Path(tmp)/'profiles.json', editor.config)
        assert load(Path(tmp)/'profiles.json') == decode(encode(editor.config))
        # Rename updates every reference, including other profiles.
        editor.config['profiles'][1].update(effect='custom', animation='Gaming Puls')
        renamed = EffectEditor(root, editor.config, 0, editor.accept_animations)
        renamed.name.set('Umbenannt');renamed.commit();root.update()
        assert all(p['animation'] == 'Umbenannt' for p in editor.config['profiles'][:2])
        # Cancel does not edit the parent's library.
        before = copy.deepcopy(editor.config)
        cancelled = EffectEditor(root, editor.config, 0, editor.accept_animations)
        cancelled.choose_group('Pfeile');cancelled.close();root.update()
        assert editor.config == before
        # Deleting a referenced animation must keep the effect and inform the user.
        editor.library_choice.set('Umbenannt')
        with patch('he_lighting.gui.messagebox.showinfo') as info:
            editor.delete_animation()
            assert info.called
        assert len(editor.config['animations']) == 1
        # Starting from the custom dropdown with an empty library must still
        # allow creation of the first definition.
        empty = Editor(tk.Toplevel(root), Path(tmp)/'empty.json')
        empty.effect.set(LABELS[-1]);empty.effect_changed()
        opened = []
        def capture(*args, **kwargs):
            instance = EffectEditor(*args, **kwargs)
            opened.append(instance)
            return instance
        with patch('he_lighting.effect_editor.EffectEditor', side_effect=capture):
            empty.create_animation()
        assert len(opened) == 1
        opened[0].commit();root.update()
        assert empty.effect.get() == LABELS[-1]
        assert empty.apply()
        assert empty.config['profiles'][0]['effect'] == 'custom'
        empty.root.destroy()
        assert not errors, errors
        print('GUI walkthrough passed: zones, keyframes, playback, assignment, rename, cancel and JSON roundtrip')
    root.destroy()


if __name__ == '__main__':
    main()
