import os
from pathlib import Path

from stylekit.godot.install import FILES, install


def test_install_copies_sources_and_fills_the_atlas(tmp_path):
    dest = install(str(tmp_path), atlas="res://assets/atlas.png")
    assert sorted(os.listdir(dest)) == sorted([*FILES, "s2_atlas.tres"])
    text = Path(dest, "s2_atlas.tres").read_text()
    assert 'path="res://assets/atlas.png"' in text and "{atlas}" not in text


def test_install_without_atlas(tmp_path):
    dest = install(str(tmp_path))
    assert "s2_atlas.tres" not in os.listdir(dest)
