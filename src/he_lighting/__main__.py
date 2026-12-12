import argparse
import json

from .model import defaults, load, save, validate


def main():
    parser = argparse.ArgumentParser(description="Onboard HE lighting profiles (experimental)")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Create an example configuration")
    init.add_argument("file")
    check = sub.add_parser("validate", help="Validate a JSON configuration")
    check.add_argument("file")
    gui = sub.add_parser("gui", help="Open the profile editor; no device needed")
    gui.add_argument("file", nargs="?", default="local-profiles.json")
    sub.add_parser("devices", help="List USB Raw HID interfaces; read-only enumeration")
    upload = sub.add_parser("upload", help="Upload to already-installed compatible custom firmware")
    upload.add_argument("file")
    upload.add_argument("--index", type=int, required=True)
    upload.add_argument("--preview", action="store_true", help="Change RAM only; do not save")
    args = parser.parse_args()
    try:
        if args.command == "init":
            from pathlib import Path
            if Path(args.file).exists():
                raise ValueError("File already exists; choose a different filename")
            save(args.file, defaults())
            print(f"Created {args.file}")
        elif args.command == "validate":
            validate(load(args.file))
            print("Valid configuration")
        elif args.command == "gui":
            from .gui import launch
            launch(args.file)
        elif args.command == "devices":
            from .device import Device
            for i, item in enumerate(Device.enumerate()):
                print(i, item.get("product_string"), f"PID={item['product_id']:04X}")
        elif args.command == "upload":
            from .device import Device
            config = load(args.file)
            devices = Device.enumerate()
            if not 0 <= args.index < len(devices):
                raise ValueError("Invalid device index")
            device = Device(devices[args.index]["path"])
            try:
                device.upload(config, persist=not args.preview)
            finally:
                device.close()
            print("Applied to RAM" if args.preview else "Saved on keyboard")
    except (ValueError, RuntimeError, OSError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
