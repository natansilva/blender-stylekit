from figure import HEAD_SCALE, build, style


def _layer(me, name):
    return [d.value for d in me.attributes[name].data]


def test_attribute_contract():
    obj = build(style("atlas"))[0]
    me = obj.data
    assert me.color_attributes["Col"].domain == "CORNER"
    for name in ("role", "fine", "part", "outline"):
        assert me.attributes[name].domain == "FACE"
    assert obj["parts"].split(",") == ["", "brow"]
    assert [s.material.name for s in obj.material_slots] == ["SK_Atlas", "Emit_glow"]


def test_meshes_are_triangulated():
    obj = build(style("toon"))[0]
    assert all(len(p.vertices) == 3 for p in obj.data.polygons)


def test_fine_part_and_outline_layers():
    me = build(style("atlas"))[0].data
    fine, part, outline = _layer(me, "fine"), _layer(me, "part"), _layer(me, "outline")
    brow = [i for i, p in enumerate(part) if p == 1]
    assert brow and all(fine[i] == 1 for i in brow)
    assert any(abs(o - HEAD_SCALE) < 1e-6 for o in outline)
    assert max(outline) == 1.0


def test_paint_covers_hand_made_faces():
    from stylekit.geo import MeshBuilder

    st = style("atlas")
    mb = MeshBuilder(st.palette, **st.mb_kwargs)
    verts = [mb.bm.verts.new(p) for p in ((0, 0, 0), (1, 0, 0), (0, 1, 0))]
    with mb.tag("flap"):
        mb.paint([mb.bm.faces.new(verts)], "metal")
    obj = st.finish(mb, "flap")[0]
    assert _layer(obj.data, "role") == [st.palette.index("metal")]
    assert obj["parts"].split(",")[_layer(obj.data, "part")[0]] == "flap"


def test_soft_box_is_rounded_only_in_soft_styles():
    from stylekit.geo import MeshBuilder, T

    pal = style("atlas").palette
    counts = []
    for soft in (0.0, 0.3):
        mb = MeshBuilder(pal, chamfer=0.0, soft=soft)
        mb.box((0.3, 0.3, 0.3), T(), "wood", soft=True)
        counts.append(len(mb.bm.faces))
    assert counts[0] == 6 and counts[1] > 6
