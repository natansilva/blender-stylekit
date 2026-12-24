"""Hand-placed low-poly surfaces for MeshBuilder: symmetric rings, open shells, shaped limbs and locks of hair.

Half rings list their points on the +X side, from the front (-Y) to the back.
"""
from itertools import pairwise

import bpy  # noqa: F401 - first: outside Blender, importing bpy is what registers mathutils
from mathutils import Matrix, Vector, noise


def points(half, z=None):
    """Vectors from (x, y, z) tuples, or from (x, y) at a common height."""
    return [Vector((*p, z)) if len(p) == 2 else Vector(p) for p in half]


def flip(p):
    return Vector((-p.x, p.y, p.z))


def ring(half, z=None):
    """Closed symmetric ring. Its first and last points are on the middle plane, so they aren't repeated."""
    half = points(half, z)
    return half + [flip(p) for p in reversed(half[1:-1])]


def shell_ring(outer, inner, z=None):
    """C-shaped ring, open at the front: around the back on the outside and back along the inside.
    Only the last point of each half is on the middle plane."""
    outer, inner = points(outer, z), points(inner, z)
    return (outer + [flip(p) for p in reversed(outer[:-1])]
            + [flip(p) for p in inner] + list(reversed(inner[:-1])))


def shell(mb, rows, color):
    """Loft open rings (see shell_ring). The rims join the outside to the inside, leaving the front open."""
    verts = [[mb.bm.verts.new(p) for p in row] for row in rows]
    for a, b in pairwise(verts):
        bridge(mb, a, b, color)
    half = len(rows[0]) // 2
    for row in (verts[0], verts[-1]):
        mb.paint([mb.bm.faces.new((row[i], row[i + 1], row[-2 - i], row[-1 - i])) for i in range(half - 1)], color)
    return [v for row in verts for v in row]


def limb_rows(stations, section, front=(0, -1, 0)):
    """Rings of a cross-section along a path. `stations`: (centre, half-width, half-depth); `section`: points
    (side, front) of a unit outline. The rings follow the path, bent halfway at each corner."""
    front = Vector(front)
    centres = [Vector(c) for c, _, _ in stations]
    rows = []
    for i, (centre, width, depth) in enumerate(stations):
        along = (centres[min(i + 1, len(centres) - 1)] - centres[max(i - 1, 0)]).normalized()
        ahead = (front - along * along.dot(front)).normalized()
        side = ahead.cross(along)
        rows.append([Vector(centre) + side * (u * width) + ahead * (v * depth) for u, v in section])
    return rows


def limb(mb, stations, section, color, front=(0, -1, 0)):
    """Loft a cross-section along a path (see limb_rows)."""
    return mb.rings(limb_rows(stations, section, front), Matrix(), color)


def bridge(mb, a, b, color):
    """Faces between two closed rows of existing vertices."""
    n = len(a)
    mb.paint([mb.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)], color)


def forked(mb, trunk, crotch, legs, color):
    """One closed surface that splits in two, such as trousers. `trunk`: half rings from the top down;
    `crotch`: front and back points on the middle plane; `legs`: function from a side (1 or -1) to the rows
    of that leg, ordered like a half ring followed by the back and front crotch points."""
    new = mb.bm.verts.new
    rows = [[new(p) for p in ring(half)] for half in trunk]
    for a, b in pairwise(rows):
        bridge(mb, a, b, color)
    front, back = (new(p) for p in crotch)
    last, half = rows[-1], len(trunk[-1])
    verts = [v for row in rows for v in row] + [front, back]
    caps = [mb.bm.faces.new(rows[0])]
    for side in (1, -1):
        row = [last[0], *(last[i if side == 1 else -i] for i in range(1, half - 1)), last[half - 1], back, front]
        for points_ in legs(side):
            following = [new(p) for p in points_]
            bridge(mb, row, following, color)
            verts += following
            row = following
        caps.append(mb.bm.faces.new(row))
    mb.paint(caps, color)
    return verts


def lock(mb, base, tip, width, thickness, facing, color, bend=(0, 0, 0)):
    """Leaf-shaped lock of hair with a ridge along its outer side. `facing`: direction the ridge points to."""
    base, tip = Vector(base), Vector(tip)
    along = (tip - base).normalized()
    out = (Vector(facing) - along * along.dot(Vector(facing))).normalized()
    side = along.cross(out)
    rows = []
    for t, w, h in ((0.0, 0.8, 1.0), (0.42, 1.0, 0.85), (1.0, 0.03, 0.04)):
        centre = base.lerp(tip, t) + Vector(bend) * (4 * t * (1 - t))
        rows.append([centre + side * width * w / 2, centre + out * thickness * h,
                     centre - side * width * w / 2, centre - out * thickness * h * 0.5])
    return mb.rings(rows, Matrix(), color)


def noise_vector(p):
    """Like mathutils.noise.noise_vector, which gives different values on each run (its seed is the clock)."""
    return Vector([noise.noise(p + Vector(offset)) for offset in ((0, 0, 0), (31.4, 7.7, 12.9), (5.3, 41.1, 23.6))])


def roughen(verts, amount, scale=9.0):
    """Shift vertices by a smooth noise, so mirrored and regular shapes look cut by hand."""
    for v in verts:
        v.co += noise_vector(v.co * scale) * amount

