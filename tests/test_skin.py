import pytest
from figure import style
from mathutils import Vector

from stylekit.geo import MeshBuilder, T
from stylekit.rig import build_armature
from stylekit.skin import Skin, bind_rest, blend, recolour, repaint
from stylekit.tools.fingerprint import fingerprint

BONES = {"a": (None, Vector((0, 0, 0)), Vector((0, 0, 0.5))), "b": ("a", Vector((0, 0, 0.5)), Vector((0, 0, 1)))}


def skinned_box(st, weights):
    mb = MeshBuilder(st.palette, **st.mb_kwargs)
    skin = Skin(mb, BONES)
    skin.bind(mb.box((0.2, 0.2, 1), T(), "wood"), weights)
    return skin, st.finish(mb, "box")


def weights_at(obj, z):
    v = next(v for v in obj.data.vertices if abs(v.co.z - z) < 1e-5)
    return {obj.vertex_groups[g.group].name: round(g.weight, 5) for g in v.groups}


@pytest.mark.parametrize("name", ["atlas", "toon"])
def test_weights_survive_finishing(name):
    skin, objects = skinned_box(style(name), lambda co: blend(co.z, -1, 1, "a", "b"))
    armature = build_armature("Rig", BONES)
    skin.attach(objects[0], armature)
    assert weights_at(objects[0], 0) == {"a": 0.5, "b": 0.5}
    assert weights_at(objects[0], 1) == {"b": 1.0}
    assert objects[0].parent == armature


def test_toon_outline_hull_is_refused():
    skin, (_, hull) = skinned_box(style("toon"), "a")
    with pytest.raises(ValueError, match="vertex groups"):
        skin.attach(hull, build_armature("Rig", BONES))


def test_bind_rest_keeps_what_is_bound():
    st = style("atlas")
    mb = MeshBuilder(st.palette, **st.mb_kwargs)
    skin = Skin(mb, BONES)
    skin.bind(mb.box((0.2, 0.2, 0.2), T(), "wood"), "a")
    mb.box((0.2, 0.2, 0.2), T(0, 0, 2), "wood")
    bind_rest(mb, skin, "b")
    obj = st.finish(mb, "boxes")[0]
    skin.attach(obj, build_armature("Rig", BONES))
    assert weights_at(obj, 0) == {"a": 1.0} and weights_at(obj, 2) == {"b": 1.0}


def test_fingerprint_tells_the_bones_apart():
    prints = []
    st, armature = style("atlas"), build_armature("Rig", BONES)
    for bone in ("a", "b", "a"):
        skin, objects = skinned_box(st, bone)
        skin.attach(objects[0], armature)
        prints.append(fingerprint(objects[0]))
    assert prints[0] == prints[2] != prints[1]


@pytest.mark.parametrize("by_role", [True, False])
def test_new_colours_keep_the_material_tag_and_outline(by_role):
    st = style("toon")
    mb = MeshBuilder(st.palette, **st.mb_kwargs)
    with mb.outline_scale(0.5), mb.tag("lamp"):
        verts = mb.box((0.2, 0.2, 0.2), T(), "wood", mat="glow", fine=True)

    def top(centre, normal):
        return "metal" if normal.z > 0.9 else None

    def marks():
        return [(f.material_index, f[mb.fine], f[mb.part], f[mb.outline]) for f in mb.bm.faces]
    before = marks()
    recolour(mb, "wood", top) if by_role else repaint(mb, verts, top)
    assert marks() == before
    metal = [f for f in mb.bm.faces if f[mb.role] == mb.palette.index("metal")]
    assert len(metal) == 1 and metal[0].normal.z > 0.9
    assert tuple(metal[0].loops[0][mb.col])[:3] == pytest.approx(mb.palette.rgb("metal"))
