import bpy
import pytest
from figure import HEAD_SCALE, build, style

from stylekit.styles import atlas as atlas_mod
from stylekit.styles import toon as toon_mod


def test_atlas_cells_hold_the_palette_colours():
    st = style("atlas")
    img = st.atlas_image()
    size = atlas_mod.CELL * atlas_mod.GRID
    assert tuple(img.size) == (size, size)
    px = list(img.pixels)
    for i, role in enumerate(st.palette.roles):
        x = (i % atlas_mod.GRID) * atlas_mod.CELL + atlas_mod.CELL // 2
        y = (i // atlas_mod.GRID) * atlas_mod.CELL + atlas_mod.CELL // 2
        k = 4 * (y * size + x)
        want = [int(st.palette.hex(role)[j:j + 2], 16) / 255 for j in (1, 3, 5)]
        assert px[k:k + 3] == pytest.approx(want, abs=1 / 255)


def test_atlas_uvs_sit_at_cell_centres():
    obj = build(style("atlas"))[0]
    cells = {round(c * atlas_mod.GRID - 0.5, 4) for d in obj.data.uv_layers["UVMap"].data for c in d.uv}
    assert all(c == int(c) for c in cells)


def test_toon_returns_mesh_and_outline_without_fine_faces():
    obj, hull = build(style("toon"))
    fine = sum(d.value for d in obj.data.attributes["fine"].data)
    assert len(hull.data.polygons) == len(obj.data.polygons) - fine
    assert hull["outline"] and hull.data.materials[0].name == "SK_Outline"
    assert hull.data.materials[0].use_backface_culling
    push = hull.modifiers["Outline"]
    assert push.type == "DISPLACE" and push.strength == pytest.approx(-toon_mod.OUTLINE)
    weights = {round(g.weight, 4) for v in hull.data.vertices for g in v.groups}
    assert round(HEAD_SCALE, 4) in weights and 1.0 in weights


def test_toon_no_outline_prefix():
    st = style("toon")
    st.no_outline = ("ground",)
    assert len(build(st, "ground_01")) == 1


def test_materials_are_reused_by_name():
    build(style("toon"), "a")
    build(style("toon"), "b")
    assert len([m for m in bpy.data.materials if m.name.startswith("SK_Toon")]) == 1
