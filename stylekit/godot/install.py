"""Copy stylekit's Godot sources into a Godot 4 project (res://stylekit/).

    python3 -m stylekit.godot.install /path/to/godot_project [--atlas res://path/atlas.png]

stylekit/godot/src is the only copy to edit; installed files are overwritten. With --atlas,
also writes res://stylekit/s2_atlas.tres pointing at that palette atlas.
"""
import argparse
import os
import shutil

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
FILES = ("s5_toon.gdshader", "s5_outline.gdshader", "s5_toon.tres", "lights.gd")


def install(project_dir, atlas=None):
    dest = os.path.join(project_dir, "stylekit")
    os.makedirs(dest, exist_ok=True)
    for name in FILES:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(dest, name))
    if atlas:
        with open(os.path.join(SRC, "s2_atlas.tres.template"), encoding="utf-8") as f:
            text = f.read().replace("{atlas}", atlas)
        with open(os.path.join(dest, "s2_atlas.tres"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--atlas")
    args = ap.parse_args()
    print("installed into", install(args.project_dir, args.atlas))
