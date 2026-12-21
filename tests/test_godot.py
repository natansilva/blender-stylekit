"""Godot side, headless: the installed sources import and the lights loader parses. Headless uses
a dummy renderer that doesn't compile shaders; checking them needs a real window (manual)."""
import shutil
import subprocess

import pytest

from stylekit.godot.install import install
from stylekit.toon_settings import ToonSettings

GODOT = shutil.which("godot")
pytestmark = pytest.mark.skipif(GODOT is None, reason="godot not installed")


def test_sources_import_and_lights_parse(tmp_path):
    (tmp_path / "project.godot").write_text('config_version=5\n\n[application]\n\nconfig/name="stylekit test"\n')
    install(str(tmp_path), toon=ToonSettings(mid_level=0.7, outline=0.03, outline_color="#203040"), ambient_lum=0.2)
    imp = subprocess.run([GODOT, "--headless", "--path", str(tmp_path), "--import"],
                         capture_output=True, text=True, check=False)
    assert imp.returncode == 0 and "ERROR" not in imp.stdout + imp.stderr
    check = subprocess.run([GODOT, "--headless", "--path", str(tmp_path), "--check-only", "--script",
                            "res://stylekit/lights.gd"], capture_output=True, text=True, check=False)
    assert check.returncode == 0, check.stdout + check.stderr
