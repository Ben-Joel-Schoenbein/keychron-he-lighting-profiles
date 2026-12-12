"""Windowed executable entry point. No USB access unless requested in the editor."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox
import traceback

from he_lighting.gui import Editor
from he_lighting.effect_editor import EffectEditor
from he_lighting.model import BLOB_SIZE, SCHEMA_VERSION, decode, defaults, encode, new_animation


def default_file():
    base = Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'AppData'/'Local')))
    return base/'HELightingProfiles'/'profiles.json'


def self_test(output):
    """CI startup test: exercise bundled Tk, model and HID imports without a device."""
    import hid
    assert callable(hid.enumerate) and callable(hid.device)
    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *error: errors.append(str(error))
    with tempfile.TemporaryDirectory() as temporary:
        editor = Editor(root, Path(temporary)/'profiles.json')
        root.update()
        config = defaults()
        config['animations'] = [new_animation('EXE Test')]
        config['profiles'][0].update(effect='custom', animation='EXE Test')
        assert decode(encode(config)) == config
        dialog = EffectEditor(root, config, 0, editor.accept_animations)
        root.update()
        dialog.choose_group('WASD')
        dialog.scrub('500')
        assert dialog.keyboard.pixels[39] == (0, 50, 128)
        assert dialog.keyboard.pixels[0] == (0, 0, 0)
        dialog.commit()
        root.update()
        assert editor.config['animations'][0]['zones'][0]['keys'] == [39, 59, 60, 61]
        assert not errors, errors
    root.destroy()
    Path(output).write_text(json.dumps(dict(ok=True, frozen=bool(getattr(sys, 'frozen', False)),
        schema=SCHEMA_VERSION, blob_size=BLOB_SIZE, hid_import=True, gui=True), indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='HE Lighting Profiles desktop editor')
    parser.add_argument('file', nargs='?', type=Path)
    parser.add_argument('--self-test', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        # Fail with a nonzero process exit and no modal error dialog in CI.
        self_test(args.self_test)
        return
    filename = args.file or default_file()
    try:
        filename.parent.mkdir(parents=True, exist_ok=True)
        root = tk.Tk()
        Editor(root, filename)
        root.mainloop()
    except Exception:
        error = traceback.format_exc()
        try:
            log = default_file().with_name('startup-error.log')
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(error, encoding='utf-8')
            details = f'Fehlerdetails: {log}'
        except OSError:
            details = error
        messagebox.showerror('HE Lighting Profiles konnte nicht starten', details)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
