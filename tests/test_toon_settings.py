"""ToonSettings is the one source of the toon look: its defaults match the shader uniforms, and
the toon.tres that install() writes sets exactly the uniforms the shaders declare."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from stylekit.godot.install import AMBIENT_LUM, SRC, install
from stylekit.toon_settings import ToonSettings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIFORM = re.compile(r"uniform\s+\w+\s+(\w+)\s*(?::\s*\w+)?\s*=\s*([^;]+);")


def _uniforms(shader):
    text = Path(SRC, shader).read_text(encoding="utf-8")
    return dict(UNIFORM.findall(text))


def _numbers(value):
    """The arguments of `vec4(...)` / `Color(...)`."""
    return [float(x) for x in value[value.index("(") + 1:value.rindex(")")].split(",")]


def _sections(tres_text):
    """Section header -> {shader_parameter name: value}."""
    out, current = {}, None
    for line in tres_text.splitlines():
        if line.startswith("["):
            current = out.setdefault(line, {})
        elif line.startswith("shader_parameter/"):
            key, value = line[len("shader_parameter/"):].split(" = ", 1)
            current[key] = value
    return out


def test_defaults_match_the_shader_uniforms():
    s = ToonSettings()
    toon = _uniforms("toon.gdshader")
    for name in ("floor_level", "mid_level", "high_level", "threshold_mid", "threshold_high"):
        assert float(toon[name]) == pytest.approx(getattr(s, name)), name
    assert float(toon["ambient_lum"]) == pytest.approx(AMBIENT_LUM)
    outline = _uniforms("outline.gdshader")
    assert float(outline["thickness"]) == pytest.approx(s.outline)
    assert _numbers(outline["outline_color"])[:3] == pytest.approx(s.outline_srgb, abs=0.5 / 255)


def test_written_tres_sets_every_uniform_of_each_shader(tmp_path):
    custom = ToonSettings(floor_level=0.3, mid_level=0.6, threshold_mid=0.3, threshold_high=0.7,
                          outline=0.035, outline_color="#102030")
    text = Path(install(str(tmp_path), toon=custom, ambient_lum=0.2), "toon.tres").read_text()
    assert "{" not in text
    sections = _sections(text)
    toon = sections["[resource]"]
    outline = sections['[sub_resource type="ShaderMaterial" id="ShaderMaterial_outline"]']
    assert set(toon) == set(_uniforms("toon.gdshader"))
    assert set(outline) == set(_uniforms("outline.gdshader"))
    assert float(toon["floor_level"]) == 0.3 and float(toon["threshold_high"]) == 0.7
    assert float(toon["ambient_lum"]) == 0.2 and float(outline["thickness"]) == 0.035
    assert _numbers(outline["outline_color"]) == pytest.approx([0x10 / 255, 0x20 / 255, 0x30 / 255, 1.0])


@pytest.mark.parametrize("kwargs", [
    {"floor_level": -0.1}, {"high_level": 1.5}, {"threshold_mid": 0.0}, {"threshold_mid": 0.7},
    {"threshold_high": 1.0}, {"outline": -0.01}, {"outline_color": "wood"}, {"outline_color": "#12345"},
])
def test_invalid_settings_are_rejected(kwargs):
    with pytest.raises(ValueError):
        ToonSettings(**kwargs)


def test_installer_imports_without_bpy():
    code = "import sys; sys.modules['bpy'] = None; import stylekit.godot.install"
    run = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=False)
    assert run.returncode == 0, run.stderr
