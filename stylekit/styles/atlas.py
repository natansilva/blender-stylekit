"""Atlas style — low poly, flat shading, one material sampling a palette atlas of flat cells.

The atlas has cells of 16 px, one per palette role in Palette.roles order, filtered with nearest:
8×8 cells (128×128) up to 64 roles, 16×16 (256×256) up to 256. Each face's UVs sit at the centre of its cell.
Faces of toned roles pick their dark/base/light cell from the face normal (dark underneath,
light on top), plus a little randomness for organic roles, seeded from the face position so it
never touches the shape RNG and repeats from build to build.
"""
import random
import zlib

import bpy  # first: outside Blender, importing bpy is what registers bmesh and mathutils

# isort: split
import bmesh

from stylekit.materials import material_map

CELL = 16
GRIDS = (8, 16)  # cells per side; a palette uses the smallest one it fits in


class Atlas:
    def __init__(self, palette, emissive_table, organic=(), chamfer=1.0):
        """`organic`: roles that get random dark spots (skin, foliage...), not only by normal."""
        self.grid = next((grid for grid in GRIDS if len(palette.roles) <= grid * grid), None)
        if self.grid is None:
            raise ValueError("palette has more roles than atlas cells")
        self.palette = palette
        self.emissive_table = emissive_table
        self.organic = set(organic)
        self.mb_kwargs = {"chamfer": chamfer}

    def atlas_image(self):
        """The palette atlas as a Blender image "SK_Atlas" (generated, not saved to disk)."""
        if "SK_Atlas" in bpy.data.images:
            return bpy.data.images["SK_Atlas"]
        size = CELL * self.grid
        img = bpy.data.images.new("SK_Atlas", size, size, alpha=False)
        px = [0.0, 0.0, 0.0, 1.0] * size * size
        for i, role in enumerate(self.palette.roles):
            cx, cy = i % self.grid, i // self.grid
            c = [int(self.palette.hex(role)[j:j + 2], 16) / 255 for j in (1, 3, 5)]
            for y in range(cy * CELL, (cy + 1) * CELL):
                for x in range(cx * CELL, (cx + 1) * CELL):
                    k = 4 * (y * size + x)
                    px[k:k + 3] = c
        img.pixels.foreach_set(px)
        img.update()
        return img

    def material(self):
        if "SK_Atlas" in bpy.data.materials:
            return bpy.data.materials["SK_Atlas"]
        mat = bpy.data.materials.new("SK_Atlas")
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.85
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = self.atlas_image()
        tex.interpolation = "Closest"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        return mat

    def tone(self, role, face):
        if role not in self.palette.toned:
            return role
        # seed from the centre summed in a fixed vertex order: the loop order can vary between
        # builds, and a different summation order can flip the last rounded digit
        pts = sorted(tuple(v.co) for v in face.verts)
        c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        nz = face.normal.z
        rnd = random.Random(zlib.crc32(f"{c[0]:.3f},{c[1]:.3f},{c[2]:.3f}".encode())).random()
        if role in self.organic:
            if nz < -0.45 or rnd < 0.15:
                return f"{role}.d"
            return f"{role}.l" if nz > 0.55 and rnd > 0.45 else role
        if nz < -0.5:
            return f"{role}.d"
        return f"{role}.l" if nz > 0.6 else role

    def finish(self, mb, name):
        bm = mb.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        uv = bm.loops.layers.uv.new("UVMap")
        roles = self.palette.roles
        for f in bm.faces:
            role = roles[f[mb.role]]
            if mb.mat_keys[f.material_index] == "base":
                role = self.tone(role, f)
            i = roles.index(role)
            u, v = ((i % self.grid) + 0.5) / self.grid, ((i // self.grid) + 0.5) / self.grid
            for loop in f.loops:
                loop[uv].uv = (u, v)
        mats = material_map(self.material(), self.emissive_table, self.palette)
        return [mb.finish(name, mats, smooth=False)]
