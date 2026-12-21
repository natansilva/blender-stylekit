import os
from pathlib import Path

from stylekit.godot.install import FILES, install


def test_install_copies_sources_and_fills_the_atlas(tmp_path):
    dest = install(str(tmp_path), atlas="res://assets/atlas.png")
    assert sorted(os.listdir(dest)) == sorted([*FILES, "toon.tres", "atlas.tres"])
    text = Path(dest, "atlas.tres").read_text()
    assert 'path="res://assets/atlas.png"' in text and "{atlas}" not in text


def test_install_without_atlas(tmp_path):
    dest = install(str(tmp_path))
    assert sorted(os.listdir(dest)) == sorted([*FILES, "toon.tres"])
