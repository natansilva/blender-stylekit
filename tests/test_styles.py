import bpy
import pytest
from figure import BASE, EMISSIVE, HEAD_SCALE, TONED, build, palette, style

from stylekit.palette import Palette
from stylekit.styles import atlas as atlas_mod
from stylekit.styles import toon as toon_mod


def _big_palette(roles):
    """The test figure's palette, filled up to `roles` roles."""
    extra = {f"c{i}": f"#{i:02X}4080" for i in range(roles - len(palette().roles))}
    return Palette({**BASE, **extra}, TONED)


@pytest.mark.parametrize(("roles", "grid"), [(9, 8), (64, 8), (65, 16), (256, 16)])
def test_atlas_cells_hold_the_palette_colours(roles, grid):
    st = style("atlas", _big_palette(roles))
    assert len(st.palette.roles) == roles and st.grid == grid
    img = st.atlas_image()
    size = atlas_mod.CELL * st.grid
    assert tuple(img.size) == (size, size)
    px = list(img.pixels)
    for i, role in enumerate(st.palette.roles):
        x = (i % st.grid) * atlas_mod.CELL + atlas_mod.CELL // 2
        y = (i // st.grid) * atlas_mod.CELL + atlas_mod.CELL // 2
        k = 4 * (y * size + x)
        want = [int(st.palette.hex(role)[j:j + 2], 16) / 255 for j in (1, 3, 5)]
        assert px[k:k + 3] == pytest.approx(want, abs=1 / 255)


@pytest.mark.parametrize("roles", [9, 65])
def test_atlas_uvs_sit_at_cell_centres(roles):
    st = style("atlas", _big_palette(roles))
    obj = build(st)[0]
    cells = {round(c * st.grid - 0.5, 4) for d in obj.data.uv_layers["UVMap"].data for c in d.uv}
    assert all(c == int(c) for c in cells)


def test_toon_returns_mesh_and_outline_without_fine_faces():
    obj, hull = build(style("toon"))
    fine = sum(d.value for d in obj.data.attributes["fine"].data)
    assert len(hull.data.polygons) == len(obj.data.polygons) - fine
    assert hull["outline"] and hull.data.materials[0].name == "SK_Outline"
    assert hull.data.materials[0].use_backface_culling
    push = hull.modifiers["Outline"]
    assert push.type == "DISPLACE" and push.strength == pytest.approx(-toon_mod.ToonSettings().outline)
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


def test_toon_settings_shape_the_materials_and_the_hull():
    settings = toon_mod.ToonSettings(floor_level=0.3, mid_level=0.6, threshold_mid=0.3, threshold_high=0.7,
                                     outline=0.035, outline_color="#102030")
    st = toon_mod.Toon(palette(), EMISSIVE, settings=settings)
    _, hull = build(st)
    ramp = next(n for n in bpy.data.materials["SK_Toon"].node_tree.nodes if n.bl_idname == "ShaderNodeValToRGB")
    stops = [v for el in ramp.color_ramp.elements for v in (el.position, el.color[0])]
    assert stops == pytest.approx([v for band in settings.bands for v in band])
    assert hull.modifiers["Outline"].strength == pytest.approx(-0.035)
    emit = next(n for n in hull.data.materials[0].node_tree.nodes if n.bl_idname == "ShaderNodeEmission")
    assert tuple(emit.inputs["Color"].default_value)[:3] == pytest.approx(st.palette.rgb("#102030"))


def test_toon_settings_must_agree_within_a_blend():
    build(style("toon"), "a")
    build(toon_mod.Toon(palette(), EMISSIVE, settings=toon_mod.ToonSettings()), "b")  # same look: reused
    with pytest.raises(ValueError, match="SK_Toon"):
        build(toon_mod.Toon(palette(), EMISSIVE, settings=toon_mod.ToonSettings(mid_level=0.7)), "c")
    with pytest.raises(ValueError, match="SK_Outline"):
        build(toon_mod.Toon(palette(), EMISSIVE, settings=toon_mod.ToonSettings(outline_color="#000000")), "d")
