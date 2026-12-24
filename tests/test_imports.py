"""Every module imports on its own with the PyPI bpy, outside Blender. That bpy registers bmesh and
mathutils only when it's imported, so a module that imports them before bpy fails there (inside
Blender, and in the other tests, bpy is already loaded and hides it)."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = [
    "stylekit.palette", "stylekit.materials", "stylekit.expressions", "stylekit.geo", "stylekit.rig",
    "stylekit.sculpt", "stylekit.skin", "stylekit.styles.atlas", "stylekit.styles.toon", "stylekit.godot.export", "stylekit.godot.install", "stylekit.tools.fingerprint",
]


@pytest.mark.parametrize("module", MODULES)
def test_module_imports_in_a_fresh_process(module):
    run = subprocess.run([sys.executable, "-c", f"import {module}"], cwd=ROOT, capture_output=True, text=True,
                         check=False)
    assert run.returncode == 0, run.stderr
