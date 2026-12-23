#!/usr/bin/env python3
"""Build keyboard.html from the ZMK keymap. Run again after changing the keymap."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYMAP = HERE.parent / "config/redox.keymap"

src = re.sub(r"/\*.*?\*/", "", KEYMAP.read_text(), flags=re.S)
src = re.sub(r"//.*", "", src)
layers = []
for name, body in re.findall(r"(\w+)\s*\{\s*bindings\s*=\s*<(.*?)>\s*;", src, flags=re.S):
    keys = [" ".join(k.split()) for k in body.split("&")[1:]]
    if len(keys) != 70:
        raise SystemExit(f"{name}: expected 70 keys, found {len(keys)}")
    layers.append({"name": name.removesuffix("_layer").capitalize(), "keys": keys})
if not layers:
    raise SystemExit("no layers found")
page = (HERE / "template.html").read_text().replace("/*LAYERS*/[]", json.dumps(layers))
(HERE / "keyboard.html").write_text(page)
print("keyboard.html:", ", ".join(l["name"] for l in layers))
