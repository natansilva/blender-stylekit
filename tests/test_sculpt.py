from figure import style
from mathutils import Vector

from stylekit.geo import MeshBuilder
from stylekit.sculpt import forked, limb, ring, roughen, shell, shell_ring

SQUARE = [(1, 1), (1, -1), (-1, -1), (-1, 1)]


def builder():
    st = style("atlas")
    return MeshBuilder(st.palette, **st.mb_kwargs)


def open_edges(mb):
    return [e for e in mb.bm.edges if len(e.link_faces) != 2]


def test_ring_is_symmetric_without_repeated_points():
    points = {tuple(p) for p in ring([(0, -1), (1, 0), (0, 1)], z=2)}
    assert points == {(0, -1, 2), (1, 0, 2), (0, 1, 2), (-1, 0, 2)}


def test_limb_is_closed_and_follows_the_path():
    mb = builder()
    verts = limb(mb, [((0, 0, 0), 0.1, 0.1), ((0, 0, 1), 0.1, 0.1), ((1, 0, 1), 0.1, 0.1)], SQUARE, "skin")
    assert not open_edges(mb)
    assert all(abs(v.co.x - 1) < 1e-6 for v in verts[-4:])


def test_forked_is_one_closed_surface():
    mb = builder()
    trunk = [[(0, -0.1, z), (0.2, 0, z), (0, 0.1, z)] for z in (1, 0.9)]

    def leg(side):
        return [[Vector((side * x, y, z)) for x, y in ((0.02, -0.08), (0.2, 0), (0.02, 0.08), (0, 0.04), (0, -0.04))]
                for z in (0.5, 0)]
    forked(mb, trunk, (Vector((0, -0.05, 0.8)), Vector((0, 0.05, 0.8))), leg, "wood")
    assert not open_edges(mb)


def test_shell_is_thick_and_open_at_the_front():
    mb = builder()
    outer, inner = [(0.1, -0.2), (0.3, 0), (0, 0.2)], [(0.1, -0.15), (0.25, 0), (0, 0.15)]
    shell(mb, [shell_ring(outer, inner, z) for z in (0, 1)], "wood")
    assert not open_edges(mb)
    assert not any(abs(f.calc_center_median().x) < 0.05 and f.calc_center_median().y < 0 for f in mb.bm.faces)


def test_roughen_depends_only_on_the_position():
    moved = []
    for _ in range(2):
        mb = builder()
        verts = limb(mb, [((0, 0, 0), 0.1, 0.1), ((0, 0, 1), 0.1, 0.1)], SQUARE, "skin")
        before = [v.co.copy() for v in verts]
        roughen(verts, 0.02)
        moved.append([tuple(v.co) for v in verts])
        assert 0 < max((v.co - b).length for v, b in zip(verts, before)) < 0.05
    assert moved[0] == moved[1]
