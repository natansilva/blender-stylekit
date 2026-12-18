import json
import math
import struct
from pathlib import Path

import bpy
from figure import HEAD_SCALE, build, style
from mathutils import Matrix

from stylekit.expressions import add_expressions
from stylekit.godot import export as gx


def _glb_json(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n])


def test_outline_alpha_per_vertex():
    obj = build(style("toon"))[0]
    gx.write_outline_alpha(obj)
    me = obj.data
    alphas = {round(c.color[3], 4) for c in me.color_attributes["Col"].data}
    assert {0.0, round(HEAD_SCALE, 4), 1.0} <= alphas
    col = me.color_attributes["Col"].data
    for v in range(len(me.vertices)):  # split corners of one vertex share one alpha
        assert len({round(col[lp.index].color[3], 5) for lp in me.loops if lp.vertex_index == v}) == 1


def test_glb_keeps_colours_extras_and_blend_shapes(tmp_path):
    obj = build(style("toon"))[0]
    obj["vis"] = "no_fps"
    add_expressions(obj, Matrix(), {"raised": {"brow": ((0, 0, 0.05), 0, 1)}})
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.scene.collection.objects.link(cam)
    path = str(tmp_path / "scene.glb")
    gx.export_glb(path, [obj, cam])
    g = _glb_json(path)
    prim = next(m for m in g["meshes"] if m["name"] == "figure")["primitives"][0]
    assert "COLOR_0" in prim["attributes"] and prim.get("targets")
    node = next(n for n in g["nodes"] if n.get("name") == "figure")
    assert node["extras"]["vis"] == "no_fps"
    assert any("camera" in n for n in g["nodes"])


def test_import_files_are_written_once(tmp_path):
    glb = str(tmp_path / "scene.glb")
    glb_import = Path(glb + ".import")
    gx.write_glb_import(glb, "res://a/scene.glb", {"S5_Toon": "res://stylekit/s5_toon.tres"}, tangents=False)
    text = glb_import.read_text()
    assert "meshes/generate_lods=false" in text and "meshes/ensure_tangents=false" in text
    assert '"use_external/path": "res://stylekit/s5_toon.tres"' in text
    glb_import.write_text("owned by godot")
    gx.write_glb_import(glb, "res://a/scene.glb", {}, tangents=True)
    assert glb_import.read_text() == "owned by godot"
    png = str(tmp_path / "atlas.png")
    gx.write_atlas_import(png, "res://a/atlas.png")
    text = Path(png + ".import").read_text()
    assert "compress/mode=0" in text and "mipmaps/generate=false" in text and "detect_3d/compress_to=0" in text


def test_lights_json(tmp_path):
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.0
    sun.rotation_euler = (math.radians(90), 0, 0)
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    lamp.location = (1, 2, 3)
    lamp["vis"] = "fps_only"
    for o in (sun, lamp):
        scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    path = tmp_path / "lights.json"
    gx.write_lights(scene, str(path))
    d = json.loads(path.read_text())
    assert d["sun"]["strength"] == 2.0
    assert d["points"][0]["position"] == [1.0, 3.0, -2.0] and d["points"][0]["vis"] == "fps_only"
