#!/usr/bin/env python3
"""Manage a pinned upstream and disposable build workspaces. Never flashes hardware."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from he_lighting.keyboard import verify_upstream

LOCK = ROOT / "upstream.lock.json"


def run(*args, cwd=None, capture=False):
    result = subprocess.run(args, cwd=cwd, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def read_lock():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if not re.fullmatch(r"[0-9a-f]{40}", lock["commit"]):
        raise ValueError("The upstream pin must be a full Git commit SHA")
    if lock["reference_target"] != "keychron/k10_he/iso":
        raise ValueError("A new target needs a reviewed adapter; do not just rename the target")
    return lock


def latest(lock):
    ref = f"refs/heads/{lock['branch']}"
    output = run("git", "ls-remote", "--heads", lock["repository"], ref, capture=True)
    fields = output.split()
    if len(fields) != 2 or not re.fullmatch(r"[0-9a-f]{40}", fields[0]) or fields[1] != ref:
        raise ValueError("Could not resolve the exact upstream branch")
    return fields[0]


def patch_check(workspace):
    patches = sorted((ROOT / "patches").glob("*.patch"))
    if len(patches) != 1:
        raise ValueError("Expected the single integration patch; review any patch-series expansion")
    for patch in patches:
        run("git", "apply", "--check", str(patch), cwd=workspace)
    return patches


def extension_digest():
    digest = hashlib.sha256()
    paths = sorted((ROOT / "firmware").glob("*")) + sorted((ROOT / "patches").glob("*.patch"))
    for path in paths:
        if path.is_file():
            digest.update(path.relative_to(ROOT).as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(lock, destination, source=None, submodules=False):
    if destination.exists():
        raise ValueError(f"Workspace already exists: {destination}. Choose a new --workspace; existing files are never deleted.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    origin = str(Path(source).resolve()) if source else lock["repository"]
    if source:
        run("git", "clone", "--no-checkout", origin, str(destination))
    else:
        run("git", "clone", "--no-checkout", "--depth=1", "--single-branch",
            "--branch", lock["branch"], origin, str(destination))
        run("git", "fetch", "--depth=1", "origin", lock["commit"], cwd=destination)
    run("git", "checkout", "--detach", lock["commit"], cwd=destination)
    if run("git", "rev-parse", "HEAD", cwd=destination, capture=True) != lock["commit"]:
        raise ValueError("Unexpected checkout revision")
    verify_upstream(destination / "keyboards/keychron/k10_he/iso")
    keymaps = destination / "keyboards" / lock["reference_target"] / "keymaps"
    keymap = keymaps / "he_lighting"
    original = keymaps / "keychron"
    code = (original / "keymap.c").read_text(encoding="utf-8")
    for hook in ("keyboard_post_init_user(", "housekeeping_task_user(", "rgb_matrix_indicators_user("):
        if hook in code:
            raise ValueError(f"Upstream already uses {hook}; merge the user hooks manually")
    dispatcher = (destination / "keyboards/keychron/common/keychron_raw_hid.c").read_text(encoding="utf-8")
    if re.search(r"\b0x[bB]0\b", dispatcher):
        raise ValueError("Upstream already references HID group 0xB0; review the protocol collision")
    patches = patch_check(destination)
    for patch in patches:
        run("git", "apply", str(patch), cwd=destination)
    shutil.copytree(original, keymap)
    with (keymap / "keymap.c").open("a", encoding="utf-8") as stream:
        stream.write('\n#include "keymap_hooks.inc"\n')
    for name in ("he_lighting_core.c", "he_lighting_core.h", "he_lighting_qmk.c", "he_lighting_qmk.h", "keymap_hooks.inc"):
        shutil.copy2(ROOT / "firmware" / name, keymap / name)
    with (keymap / "config.h").open("a", encoding="utf-8") as stream:
        stream.write("\n" + (ROOT / "firmware/keymap_config.h").read_text(encoding="utf-8"))
    with (keymap / "rules.mk").open("a", encoding="utf-8") as stream:
        stream.write("\nOPT_DEFS += -DHE_LIGHTING_ENABLE\nSRC += he_lighting_core.c he_lighting_qmk.c\n")
    if submodules:
        run("git", "submodule", "sync", "--recursive", cwd=destination)
        run("git", "submodule", "update", "--init", "--recursive", cwd=destination)
    marker = dict(lock, extension_sha256=extension_digest())
    (destination / ".he-lighting-workspace.json").write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared reference workspace: {destination}")
    print(lock["hardware_note"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "update", "prepare", "check-patches", "build"))
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--source", help="Use an existing local upstream clone instead of the network")
    parser.add_argument("--submodules", action="store_true")
    args = parser.parse_args()
    try:
        lock = read_lock()
        workspace = (args.workspace or ROOT / ".work" / f"qmk-{lock['commit'][:12]}").resolve()
        if args.command in ("check", "update"):
            new = latest(lock)
            print(f"Pinned: {lock['commit']}\nLatest: {new}")
            if new != lock["commit"]:
                print(f"Compare: https://github.com/Keychron/qmk_firmware/compare/{lock['commit']}...{new}")
                if args.command == "update":
                    lock["commit"], lock["hardware_verified"] = new, False
                    LOCK.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
                    print("Updated pin. Prepare a NEW workspace, review the diff, test, then commit the lockfile.")
        elif args.command == "prepare":
            prepare(lock, workspace, args.source, args.submodules)
        elif args.command == "check-patches":
            source = Path(args.source).resolve() if args.source else workspace
            if run("git", "rev-parse", "HEAD", cwd=source, capture=True) != lock["commit"]:
                raise ValueError("Patch check needs the pinned upstream revision")
            patch_check(source)
            print("Integration patch applies cleanly")
        elif args.command == "build":
            marker = json.loads((workspace / ".he-lighting-workspace.json").read_text(encoding="utf-8"))
            if marker["commit"] != lock["commit"]:
                raise ValueError("Workspace revision does not match the current pin")
            if marker.get("extension_sha256") != extension_digest():
                raise ValueError("Extension changed since preparation. Prepare a new --workspace to avoid building stale copied code.")
            print("Building a REFERENCE firmware; Ultra-Fast ISO hardware remains unverified.")
            run("make", f"{lock['reference_target']}:he_lighting", cwd=workspace)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
