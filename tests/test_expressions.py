from figure import build, style
from mathutils import Matrix

from stylekit.expressions import add_expressions


def test_expressions_move_only_tagged_parts_and_start_at_zero():
    obj = build(style("atlas"))[0]
    add_expressions(obj, Matrix(), {"raised": {"brow": ((0, 0, 0.05), 0, 1)}})
    keys = obj.data.shape_keys.key_blocks
    assert [k.name for k in keys] == ["Basis", "raised"] and keys["raised"].value == 0.0
    part = obj.data.attributes["part"].data
    brow = {v for p in obj.data.polygons if part[p.index].value == 1 for v in p.vertices}
    moved = {i for i, (a, b) in enumerate(zip(keys["Basis"].data, keys["raised"].data)) if (a.co - b.co).length > 1e-6}
    assert moved == brow


def test_mesh_without_parts_gets_no_keys():
    obj = build(style("atlas"))[0]
    del obj["parts"]
    add_expressions(obj, Matrix(), {"raised": {"brow": ((0, 0, 0.05), 0, 1)}})
    assert obj.data.shape_keys is None
