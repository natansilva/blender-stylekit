import json
import math
import struct
from pathlib import Path

import bpy
import pytest
from figure import HEAD_SCALE, build, style
from mathutils import Matrix
from rigged_figure import build_arm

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
    col = me.color_attributes["Col"].data
    alphas = {round(c.color[3], 4) for c in col}
    assert {0.0, round(HEAD_SCALE, 4), 1.0} <= alphas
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


def test_rigged_glb_has_the_skin_the_action_and_the_blend_shapes(tmp_path):
    (armature, mesh), _ = build_arm("bend-loop")
    mesh.shape_key_add(name="Basis")
    mesh.shape_key_add(name="swollen").data[0].co.x += 0.1
    path = str(tmp_path / "arm.glb")
    gx.export_rigged_glb(path, [armature, mesh])
    g = _glb_json(path)
    assert {g["nodes"][j]["name"] for j in g["skins"][0]["joints"]} == {"upper", "lower"}
    assert [a["name"] for a in g["animations"]] == ["bend-loop"]
    prim = g["meshes"][0]["primitives"][0]
    assert {"JOINTS_0", "WEIGHTS_0", "COLOR_0"} <= set(prim["attributes"]) and len(prim["targets"]) == 1


def test_discarded_rig_stays_out_of_the_next_export(tmp_path):
    kept = bpy.data.actions.new("someone else's")
    objects, action = build_arm("first")
    gx.discard_rig(objects, [action])
    assert list(bpy.data.actions) == [kept] and not bpy.data.armatures
    bpy.data.actions.remove(kept)
    objects, _ = build_arm("second")
    path = str(tmp_path / "arm.glb")
    gx.export_rigged_glb(path, objects)
    assert [a["name"] for a in _glb_json(path)["animations"]] == ["second"]


def test_import_files_are_written_once(tmp_path):
    glb = str(tmp_path / "scene.glb")
    glb_import = Path(glb + ".import")
    gx.write_glb_import(glb, "res://a/scene.glb", {"SK_Toon": "res://stylekit/toon.tres"}, tangents=False)
    text = glb_import.read_text()
    assert "meshes/generate_lods=false" in text and "meshes/ensure_tangents=false" in text
    assert '"use_external/path": "res://stylekit/toon.tres"' in text
    glb_import.write_text("owned by godot")
    gx.write_glb_import(glb, "res://a/scene.glb", {}, tangents=True)
    assert glb_import.read_text() == "owned by godot"
    png = str(tmp_path / "atlas.png")
    gx.write_atlas_import(png, "res://a/atlas.png")
    text = Path(png + ".import").read_text()
    assert "compress/mode=0" in text and "mipmaps/generate=false" in text and "detect_3d/compress_to=0" in text


@pytest.mark.parametrize("subresources", [
    '{}',
    '{\n"materials": {}\n}',
    '{\n"nodes": {"A": {"x": 1}}\n}',
    '{\n"materials": {\n"SK_Atlas": {\n"use_external/enabled": false\n}\n}\n}',
])
def test_existing_import_gets_only_the_missing_materials(tmp_path, subresources):
    glb = str(tmp_path / "scene.glb")
    glb_import = Path(glb + ".import")
    head, tail = '[remap]\nuid="uid://abc"\n\n[params]\n\nmeshes/generate_lods=true\n', "\ngltf/naming_version=2\n"
    glb_import.write_text(f"{head}_subresources={subresources}{tail}")
    materials = {"SK_Atlas": "res://atlas.tres", "SK_New": "res://new.tres"}
    gx.write_glb_import(glb, "res://a/scene.glb", materials, tangents=False)
    text = glb_import.read_text()
    assert text.startswith(head) and text.endswith(tail)
    found = json.loads(text[len(head) + len("_subresources="):-len(tail)])
    old = json.loads(subresources)
    assert found["materials"]["SK_New"]["use_external/path"] == "res://new.tres"
    assert found["materials"]["SK_Atlas"] == old.get("materials", {}).get("SK_Atlas", {
        "use_external/enabled": True, "use_external/path": "res://atlas.tres", "use_external/fallback_path": "res://atlas.tres"})
    assert found.get("nodes") == old.get("nodes")
    gx.write_glb_import(glb, "res://a/scene.glb", materials, tangents=False)
    assert glb_import.read_text() == text


def test_import_without_subresources_is_refused(tmp_path):
    glb = str(tmp_path / "scene.glb")
    Path(glb + ".import").write_text("[remap]\n")
    with pytest.raises(ValueError, match="SK_New"):
        gx.write_glb_import(glb, "res://a/scene.glb", {"SK_New": "res://new.tres"}, tangents=False)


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
