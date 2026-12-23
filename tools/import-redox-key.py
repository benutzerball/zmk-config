#!/usr/bin/env python3
"""Put the pairing key exported from Windows into Fedora's Bluetooth settings.

    sudo python3 import-redox-key.py /path/to/redox-key.txt

Fedora must still have its own "Redox" entry from an earlier pairing. Only the key
in that entry is replaced. The old entry is backed up, and Bluetooth restarts.
"""
import argparse
import configparser
import os
import re
import subprocess
import sys
from pathlib import Path

# BlueZ may keep the same key under more than one of these.
SECTIONS = ("LongTermKey", "PeripheralLongTermKey", "SlaveLongTermKey")


def mac(text):
    if not re.fullmatch(r"[0-9a-fA-F]{12}", text):
        sys.exit(f"Unexpected Bluetooth address in the key file: {text!r}")
    return ":".join(re.findall("..", text.upper()))


def parser():
    p = configparser.ConfigParser(interpolation=None)
    p.optionxform = str
    return p


def replace_key(text, ltk):
    """Return the info file with the key replaced, keeping every other line."""
    info = parser()
    info.read_string(text)
    present = [s for s in SECTIONS if info.has_option(s, "Key")]
    if not present:
        sys.exit("Fedora's entry has no pairing key. Pair the keyboard in Fedora once, "
                 "then redo the Windows pairing and export.")
    for s in present:
        if info.getint(s, "EDiv", fallback=0) or info.getint(s, "Rand", fallback=0):
            sys.exit("Fedora paired with the older 'legacy' method, which this script "
                     "does not handle. Nothing was changed.")
    out, section = [], None
    for line in text.splitlines(keepends=True):
        head = re.match(r"\[(.+)\]", line)
        if head:
            section = head[1]
        elif section in present and line.startswith("Key="):
            line = f"Key={ltk}\n"
        out.append(line)
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keyfile", type=Path)
    ap.add_argument("--root", type=Path, default=Path("/var/lib/bluetooth"))
    ap.add_argument("--backup-dir", type=Path, default=Path("/root"))
    ap.add_argument("--no-service", action="store_true", help="do not restart Bluetooth (for tests)")
    args = ap.parse_args()
    if not args.no_service and os.geteuid() != 0:
        sys.exit("Please run this with sudo.")

    keys = parser()
    try:
        keys.read_string(args.keyfile.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, configparser.Error) as e:
        sys.exit(f"Cannot read the key file: {e}")

    matches = []
    for name in keys.sections():
        adapter, _, device = name.partition("/")
        info = args.root / mac(adapter) / mac(device) / "info"
        if info.is_file():
            matches.append((keys[name], info))
        else:
            print(f"No Fedora entry for keyboard {mac(device)} on adapter {mac(adapter)}")
    if len(matches) != 1:
        sys.exit(f"Expected exactly one matching keyboard, found {len(matches)}. Nothing was changed.")

    key, info = matches[0]
    ltk = key.get("ltk", "").upper()
    if not re.fullmatch(r"[0-9A-F]{32}", ltk) or key.getint("keylength", 0) not in (0, 16):
        sys.exit("The exported key is not a full 16-byte key. Nothing was changed.")
    if key.getint("ediv", 0) or key.getint("rand", 0):
        sys.exit("Windows paired with the older 'legacy' method, which this script does not "
                 "handle. Nothing was changed.")
    replace_key(info.read_text(), ltk)  # check before touching Bluetooth

    if not args.no_service:
        subprocess.run(["systemctl", "stop", "bluetooth"], check=True)
    try:
        # Read again: Bluetooth may have saved the entry while stopping.
        old = info.read_text()
        new = replace_key(old, ltk)
        if new == old:
            print("Fedora already has this key.")
        else:
            backup = args.backup_dir / "redox-bluetooth-info.bak"
            n = 1
            while backup.exists():
                n += 1
                backup = args.backup_dir / f"redox-bluetooth-info-{n}.bak"
            with os.fdopen(os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(old)
            info.write_text(new)  # in place, so owner, mode and SELinux label stay
            print(f"Key replaced. The previous entry is saved in {backup}")
    finally:
        if not args.no_service:
            subprocess.run(["systemctl", "start", "bluetooth"], check=True)
    print(f"Once the keyboard connects, delete the key file: {args.keyfile}")


if __name__ == "__main__":
    main()
