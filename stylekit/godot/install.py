"""Copy stylekit's Godot sources into a Godot 4 project (res://stylekit/).

    python3 -m stylekit.godot.install /path/to/godot_project [--atlas res://path/atlas.png]

stylekit/godot/src is the only copy to edit; installed files are overwritten. Always writes
res://stylekit/toon.tres with the toon settings (the defaults from the command line); with
--atlas, also writes res://stylekit/atlas.tres pointing at that palette atlas.
"""
import argparse
import os
import shutil

from stylekit.toon_settings import ToonSettings

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
FILES = ("toon.gdshader", "outline.gdshader", "lights.gd")
AMBIENT_LUM = 0.11  # the world light Blender adds to the toon light level, calibrated on the test scene


def _toon_tres(toon, ambient_lum):
    r, g, b = toon.outline_srgb
    with open(os.path.join(SRC, "toon.tres.template"), encoding="utf-8") as f:
        return f.read().format(
            floor_level=repr(toon.floor_level), mid_level=repr(toon.mid_level), high_level=repr(toon.high_level),
            threshold_mid=repr(toon.threshold_mid), threshold_high=repr(toon.threshold_high),
            ambient_lum=repr(float(ambient_lum)), thickness=repr(toon.outline),
            outline_r=repr(r), outline_g=repr(g), outline_b=repr(b))


def install(project_dir, atlas=None, toon=None, ambient_lum=AMBIENT_LUM):
    """`toon`: the ToonSettings the assets were built with (defaults when None). `ambient_lum`:
    the light level the scene's ambient adds in Godot (one toon.tres per project)."""
    dest = os.path.join(project_dir, "stylekit")
    os.makedirs(dest, exist_ok=True)
    for name in FILES:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(dest, name))
    with open(os.path.join(dest, "toon.tres"), "w", encoding="utf-8", newline="\n") as f:
        f.write(_toon_tres(toon or ToonSettings(), ambient_lum))
    if atlas:
        with open(os.path.join(SRC, "atlas.tres.template"), encoding="utf-8") as f:
            text = f.read().replace("{atlas}", atlas)
        with open(os.path.join(dest, "atlas.tres"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--atlas")
    args = ap.parse_args()
    print("installed into", install(args.project_dir, args.atlas))
