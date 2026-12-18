import os
import sys

import bpy
import pytest

sys.path.insert(0, os.path.dirname(__file__))


@pytest.fixture(autouse=True)
def empty_scene():
    """Every test starts from an empty Blender file (no leftover materials or images)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    yield
