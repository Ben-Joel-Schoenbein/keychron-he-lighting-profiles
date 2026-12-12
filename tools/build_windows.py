#!/usr/bin/env python3
"""Build and test a standalone Windows x64 editor; never builds/flashes firmware."""
import hashlib
from importlib import metadata
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'HELightingProfiles'


def run(*command, capture=False, timeout=None):
    result = subprocess.run(command, cwd=ROOT, check=True, text=True, timeout=timeout,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def main():
    if sys.platform != 'win32' or struct.calcsize('P') != 8:
        raise SystemExit('Build on 64-bit Windows with 64-bit Python, or use the Windows app workflow.')
    if run('git', 'status', '--porcelain', capture=True):
        raise SystemExit('Commit your changes before building so included source matches the executable.')
    commit = run('git', 'rev-parse', 'HEAD', capture=True)
    dist = ROOT/'dist'/'windows'
    package = ROOT/'.work'/'windows-package'
    package.mkdir(parents=True, exist_ok=True)
    run(sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed',
        '--name', NAME, '--paths', str(ROOT/'src'), '--collect-submodules', 'he_lighting',
        '--hidden-import', 'hid', '--noupx', '--distpath', str(dist),
        '--workpath', str(ROOT/'.work'/'windows-build'), '--specpath', str(ROOT/'.work'/'windows-spec'),
        str(ROOT/'tools'/'windows_entry.py'))
    executable = dist/(NAME+'.exe')
    report = ROOT/'.work'/'windows-self-test.json'
    report.unlink(missing_ok=True)
    # Windowed processes must be awaited explicitly. A modal/crashed app times out.
    run(str(executable), '--self-test', str(report), timeout=90)
    expected = json.loads(report.read_text(encoding='utf-8'))
    if not expected.get('ok') or not expected.get('frozen') or not expected.get('hid_import') or not expected.get('gui'):
        raise SystemExit('Frozen application startup test failed')
    source = package/'source.zip'
    run('git', 'archive', '--format=zip', '--output='+str(source), 'HEAD')
    manifest = dict(commit=commit, python=sys.version, pyinstaller=metadata.version('pyinstaller'),
        hidapi=metadata.version('hidapi'), executable_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
        test=expected, hardware_verified=False)
    archive = package/'HE-Lighting-Profiles-Windows-x64.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(executable, executable.name)
        bundle.write(ROOT/'LICENSE', 'LICENSE')
        bundle.write(source, 'source.zip')
        bundle.write(ROOT/'docs'/'windows_exe_de.md', 'Anleitung.md')
        for path in sorted((ROOT/'examples').glob('*.json')):
            bundle.write(path, 'examples/'+path.name)
        bundle.writestr('build.json', json.dumps(manifest, indent=2)+'\n')
        bundle.writestr('README-DE.txt',
            'HE Lighting Profiles – Windows x64\n\n'
            'ZIP entpacken und HELightingProfiles.exe doppelklicken. Python ist enthalten.\n'
            'JSON-Dateien mit JSON öffnen laden und mit JSON speichern sichern.\n'
            'Die EXE ist der Editor; sie flasht keine Firmware. USB-Konfiguration benötigt bereits\n'
            'installierte kompatible Projekt-Firmware. Hardwareunterstützung bleibt ungeprüft.\n\n'
            'Quellcode dieses Builds: source.zip\n'
            'Git-Commit: '+commit+'\n'
            'https://github.com/Ben-Joel-Schoenbein/keychron-he-lighting-profiles/tree/'+commit+'\n')
        # Preserve distribution license files beside the application, including
        # bundled Python/Tcl/Tk and the HID binding/bootloader notices.
        for distribution in ('hidapi', 'pyinstaller'):
            info = metadata.distribution(distribution)
            for path in info.files or []:
                if any(term in path.name.lower() for term in ('license', 'copying', 'notice')):
                    file = Path(info.locate_file(path))
                    if file.is_file():
                        bundle.write(file, 'licenses/'+distribution+'/'+str(path).replace('..', '_'))
        for relative in ('LICENSE.txt', 'tcl/tcl8.6/license.terms', 'tcl/tk8.6/license.terms'):
            path = Path(sys.base_prefix)/relative
            if path.is_file():
                bundle.write(path, 'licenses/python/'+relative)
    source.unlink()  # source is distributed inside the app ZIP
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    (package/'SHA256SUMS.txt').write_text(checksum+'  '+archive.name+'\n', encoding='utf-8')
    print(f'Created and startup-tested: {archive}')
    print(f'SHA256: {checksum}')


if __name__ == '__main__':
    main()
