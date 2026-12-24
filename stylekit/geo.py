"""Mesh building: matrix helpers and the MeshBuilder.

A MeshBuilder accumulates primitives into one bmesh. Every face carries a colour
(stored in the "Col" corner colour attribute, which glTF exports as COLOR_0), its palette
role, a "fine" flag (small parts the toon outline skips), a named part (`with mb.tag("brow_r")`,
used to build facial shape keys) and a material key ("base", "glow", "eye", ...) resolved to
slots when the mesh is finished.

Attribute contract of a finished mesh (what the styles and the Godot exporter read):
- "Col": corner FLOAT_COLOR, the face's palette colour (linear);
- "role": face INT, index of the face's palette role (Palette.roles order);
- "fine": face INT, 1 on small parts (no toon outline);
- "part": face INT, index into obj["parts"] (comma-separated names, "" = untagged);
- "outline": face FLOAT, toon outline thickness factor (1 = full);
- material slots follow the material keys used ("base", plus project keys such as "glow").
Meshes are triangulated and their elements put in a canonical order, so builds repeat.
"""
import math
import random
from contextlib import contextmanager
from itertools import pairwise

import bpy  # first: outside Blender, importing bpy is what registers bmesh and mathutils

# isort: split
import bmesh
from mathutils import Matrix, Vector


def T(x=0.0, y=0.0, z=0.0) -> Matrix:
    return Matrix.Translation((x, y, z))


def R(axis: str, deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x=1.0, y=None, z=None) -> Matrix:
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal((x, y, z, 1.0))


def ortho(v: Vector, d: Vector) -> Vector:
    """Component of v perpendicular to the unit vector d, normalised."""
    return (v - d * v.dot(d)).normalized()


def along(origin, d) -> Matrix:
    """Matrix at `origin` whose local +Z points along `d` (boxes grow from z=0 along d)."""
    d = d.normalized()
    x = ortho(Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0)), d)
    return Matrix.Translation(origin) @ Matrix((x, d.cross(x), d)).transposed().to_4x4()


def frame(origin, x, y, z) -> Matrix:
    """Matrix at `origin` with the given local axes."""
    return Matrix.Translation(origin) @ Matrix((x, y, z)).transposed().to_4x4()


def oval(y, z, rx, ry, n=8, droop=0.0):
    """Horizontal ring of n points (for `rings`): half-widths rx/ry, centred at (0, y, z).
    `droop` lowers the front (-Y side)."""
    return [Vector((rx * math.cos(t), y + ry * math.sin(t), z - droop * math.sin(t)))
            for t in (2 * math.pi * (k + 0.5) / n for k in range(n))]


class MeshBuilder:
    def __init__(self, palette, jitter=0.0, seed=0, detail=1.0, subdiv_add=0, noise_mult=1.0, chamfer=1.0,
                 soft=0.0):
        """`palette` is the project's stylekit.palette.Palette; colours are given by role name.
        `detail` multiplies cylinder/lathe/tube segments, `subdiv_add` adds icosphere
        subdivisions, `noise_mult` scales icosphere noise (smoother styles), `chamfer` scales
        the baked chamfer of boxes (0 turns it off) and `soft` > 0 rounds boxes marked soft
        (a 3-segment bevel of that fraction of the smallest side)."""
        self.palette = palette
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("Col")
        self.role = self.bm.faces.layers.int.new("role")
        self.fine = self.bm.faces.layers.int.new("fine")
        self.part = self.bm.faces.layers.int.new("part")
        self.part_names = [""]
        self._part = 0
        self.outline = self.bm.faces.layers.float.new("outline")
        self._outline = 1.0
        self.jitter = jitter
        self.chamfer = chamfer
        self.soft = soft
        self.detail = detail
        self.subdiv_add = subdiv_add
        self.noise_mult = noise_mult
        self.rng = random.Random(seed)
        self.mat_keys: list[str] = []

    @contextmanager
    def tag(self, name):
        """Faces painted inside the block belong to the part `name`."""
        if name not in self.part_names:
            self.part_names.append(name)
        prev, self._part = self._part, self.part_names.index(name)
        try:
            yield
        finally:
            self._part = prev

    @contextmanager
    def outline_scale(self, k):
        """Faces painted inside the block ask for an outline k times the style's thickness."""
        prev, self._outline = self._outline, k
        try:
            yield
        finally:
            self._outline = prev

    def _segs(self, segs):
        return max(3, round(segs * self.detail))

    # -- colouring -------------------------------------------------------
    def paint(self, faces, color, mat="base", fine=False):
        """Give faces their colour (palette role), material key and the current tag and outline scale.
        Every face needs it: the primitives do it, call it for faces made directly in `bm`."""
        if mat not in self.mat_keys:
            self.mat_keys.append(mat)
        idx = self.mat_keys.index(mat)
        base = self.palette.rgb(color)
        role = self.palette.index(color)
        for f in faces:
            k = 1.0 + self.rng.uniform(-self.jitter, self.jitter)
            c = (*(min(1.0, ch * k) for ch in base), 1.0)
            f.material_index = idx
            f[self.role] = role
            f[self.fine] = int(fine)
            f[self.part] = self._part
            f[self.outline] = self._outline
            for loop in f.loops:
                loop[self.col] = c

    @staticmethod
    def _faces_of(verts):
        return list(dict.fromkeys(f for v in verts for f in v.link_faces))  # ordered: reproducible builds

    # -- primitives ------------------------------------------------------
    def box(self, size, m: Matrix, color, mat="base", taper=1.0, taper_y=None, chamfer=0.0, fine=False,
            soft=False):
        """Box centred on X/Y with its base at z=0, then transformed by m.
        `taper` scales the top face (x and y, or only x when taper_y is given).
        `chamfer` bevels every edge by that fraction of the smallest side (scaled by the
        builder's chamfer setting); a `soft` box is rounded instead when the builder is soft."""
        verts = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        ty = taper if taper_y is None else taper_y
        for v in verts:
            v.co.z += 0.5
            if v.co.z > 0.5:
                v.co.x *= taper
                v.co.y *= ty
        bmesh.ops.transform(self.bm, verts=verts, matrix=S(*size))
        amount, segments = min(size) * chamfer * self.chamfer, 1
        if soft and self.soft > 0:
            amount, segments = min(size) * self.soft, 3
        if amount > 0:
            edges = list(dict.fromkeys(e for v in verts for e in v.link_edges))
            res = bmesh.ops.bevel(self.bm, geom=edges + verts, offset=amount, segments=segments,
                                  affect="EDGES", clamp_overlap=True)
            verts = [v for v in verts if v.is_valid] + list(res["verts"])
        bmesh.ops.transform(self.bm, verts=verts, matrix=m)
        self.paint(self._faces_of(verts), color, mat, fine)
        return verts

    def cyl(self, r, h, m: Matrix, color, segs=8, r_top=None, mat="base"):
        """Cylinder/cone with its base at z=0."""
        verts = bmesh.ops.create_cone(
            self.bm, cap_ends=True, segments=self._segs(segs), radius1=r,
            radius2=r if r_top is None else r_top, depth=h,
        )["verts"]
        bmesh.ops.transform(self.bm, verts=verts, matrix=m @ T(0, 0, h / 2))
        self.paint(self._faces_of(verts), color, mat)
        return verts

    def ico(self, radius, m: Matrix, color, subdiv=1, noise=0.0, mat="base"):
        verts = bmesh.ops.create_icosphere(
            self.bm, subdivisions=subdiv + self.subdiv_add, radius=radius)["verts"]
        noise *= self.noise_mult
        for v in verts:
            v.co *= 1.0 + self.rng.uniform(-noise, noise)
        bmesh.ops.transform(self.bm, verts=verts, matrix=m)
        self.paint(self._faces_of(verts), color, mat)
        return verts

    def lathe(self, profile, m: Matrix, colors, segs=8, mat="base"):
        """Revolve [(radius, z), ...] around Z. `colors` is one colour or one per band."""
        segs = self._segs(segs)
        rings = []
        for r, z in profile:
            rings.append([
                self.bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                   r * math.sin(2 * math.pi * i / segs), z))
                for i in range(segs)
            ])
        bands = []
        for a, b in pairwise(rings):
            bands.append([self.bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
                          for i in range(segs)])
        bottom = [self.bm.faces.new(list(reversed(rings[0])))] if profile[0][0] > 0 else []
        top = [self.bm.faces.new(rings[-1])] if profile[-1][0] > 0 else []
        all_verts = [v for ring in rings for v in ring]
        bmesh.ops.remove_doubles(self.bm, verts=all_verts, dist=1e-5)
        all_verts = [v for v in all_verts if v.is_valid]
        bmesh.ops.transform(self.bm, verts=all_verts, matrix=m)
        cols = colors if isinstance(colors, list) else [colors] * len(bands)
        for faces, c in [*zip(bands, cols), (bottom, cols[0]), (top, cols[-1])]:
            self.paint([f for f in faces if f.is_valid], c, mat)
        return all_verts

    def prism(self, points_xz, depth, m: Matrix, color, mat="base"):
        """Extrude a 2D polygon (in the XZ plane, counter-clockwise) along Y, centred."""
        front = [self.bm.verts.new((x, -depth / 2, z)) for x, z in points_xz]
        back = [self.bm.verts.new((x, depth / 2, z)) for x, z in points_xz]
        n = len(points_xz)
        faces = [self.bm.faces.new(front), self.bm.faces.new(list(reversed(back)))]
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((front[j], front[i], back[i], back[j])))
        bmesh.ops.transform(self.bm, verts=front + back, matrix=m)
        self.paint(faces, color, mat)
        return front + back

    def rings(self, rings, m: Matrix, color, mat="base", ragged=0.0, fine=False):
        """Closed tube through rings of points (all rings the same length); caps are fanned
        into triangles. `ragged` zig-zags the last ring (a torn hem or sleeve)."""
        rows = [[self.bm.verts.new(p) for p in ring] for ring in rings]
        n = len(rows[0])
        faces = []
        for a, b in pairwise(rows):
            for i in range(n):
                faces.append(self.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
        if ragged:
            for i, v in enumerate(rows[-1]):
                v.co.z += ragged * (1 if i % 2 else -0.6)
        caps = [self.bm.faces.new(rows[0][::-1]), self.bm.faces.new(rows[-1])]
        tris = bmesh.ops.triangulate(self.bm, faces=caps)["faces"]
        verts = [v for row in rows for v in row]
        bmesh.ops.transform(self.bm, verts=verts, matrix=m)
        self.paint(faces + list(tris), color, mat, fine)
        return verts

    def tube(self, points, radii, m: Matrix, color, n=7, ref=None, mat="base", ragged=0.0, fine=False):
        """Tube along `points` (Vectors); `radii` gives a radius or (r_side, r_ref) per point.
        `ref` orients the ring's second axis (keeps flat limbs facing the right way)."""
        n = self._segs(n)
        ref = Vector((0, 1, 0)) if ref is None else ref
        ring_list = []
        for i, p in enumerate(points):
            d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            b = ortho(ref, d)
            a = b.cross(d)
            ra, rb = radii[i] if isinstance(radii[i], tuple) else (radii[i], radii[i])
            ring_list.append([p + a * ra * math.cos(t) + b * rb * math.sin(t)
                              for t in (2 * math.pi * (k + 0.5) / n for k in range(n))])
        return self.rings(ring_list, m, color, mat, ragged, fine)

    def claw(self, base, direction, curve, length, radius, m: Matrix, color, fine=True):
        """Curved, tapering spike (claw, tooth, horn): three rings ending almost in a point."""
        d = direction.normalized()
        mid = base + d * length * 0.55
        tip = mid + (d + curve).normalized() * length * 0.5
        ref = Vector((1, 0, 0)) if abs(d.x) < 0.8 else Vector((0, 1, 0))
        return self.tube([base, mid, tip], [radius, radius * 0.75, radius * 0.08], m, color,
                         n=5, ref=ref, fine=fine)

    # -- output ------------------------------------------------------------
    def _canonical_starts(self):
        """Rebuild faces so each starts at its lowest vertex (by position). Triangulation picks
        between equal diagonals by where a face starts, and bevel starts faces anywhere."""
        def pos(v):
            return tuple(round(c, 5) for c in v.co)
        bm = self.bm
        loop_layers = [(lay, "uv") for lay in bm.loops.layers.uv.values()] + \
                      [(lay, "col") for lay in bm.loops.layers.float_color.values()]
        face_layers = [*bm.faces.layers.int.values(), *bm.faces.layers.float.values()]
        for f in list(bm.faces):
            loops = list(f.loops)
            first = min(range(len(loops)), key=lambda i: pos(loops[i].vert))
            if first == 0:
                continue
            loops = loops[first:] + loops[:first]
            verts = [lp.vert for lp in loops]
            corner_data = [[tuple(lp[lay].uv) if kind == "uv" else tuple(lp[lay]) for lay, kind in loop_layers]
                           for lp in loops]
            face_values, material_index, smooth = [f[lay] for lay in face_layers], f.material_index, f.smooth
            bm.faces.remove(f)
            nf = bm.faces.new(verts)
            for lay, value in zip(face_layers, face_values):
                nf[lay] = value
            nf.material_index, nf.smooth = material_index, smooth
            for lp, values in zip(nf.loops, corner_data):
                for (lay, kind), value in zip(loop_layers, values):
                    if kind == "uv":
                        lp[lay].uv = value
                    else:
                        lp[lay] = value

    def canonical_order(self):
        """Sort vertices and faces by position. Some bmesh operators (bevel) create elements in
        an order that depends on memory addresses, so without this two builds of the same
        code give the same shapes in a different order (different files, different GLBs)."""
        def r(vec):
            return tuple(round(c, 5) for c in vec)

        def by_rank(seq, key):  # BMElemSeq.sort only takes numeric keys
            rank = {e: i for i, e in enumerate(sorted(seq, key=key))}
            seq.sort(key=lambda e: rank[e])
            seq.index_update()

        def data(f):  # what tells apart faces that sit on top of each other
            return (f[self.role], f.material_index, f[self.part], f[self.fine], round(f[self.outline], 5))

        by_rank(self.bm.verts, lambda v: (r(v.co), sorted((r(f.calc_center_median()), data(f)) for f in v.link_faces)))
        by_rank(self.bm.faces, lambda f: (r(f.calc_center_median()), data(f), sorted(r(v.co) for v in f.verts),
                                          sorted(v.index for v in f.verts)))

    def finish(self, name: str, materials, smooth=False):
        """Write to a new object. `materials` maps material key -> bpy Material.
        The mesh is triangulated here, in a fixed way, so renderers and engines don't each
        split quads and n-gons their own way (which also made builds non-reproducible)."""
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self._canonical_starts()
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        self.canonical_order()
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for key in self.mat_keys:
            me.materials.append(materials[key])
        for p in me.polygons:
            p.use_smooth = smooth
        obj = bpy.data.objects.new(name, me)
        obj["parts"] = ",".join(self.part_names)
        bpy.context.scene.collection.objects.link(obj)
        return obj
