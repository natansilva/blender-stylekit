"""Facial expressions as shape keys, built from the parts a MeshBuilder tagged (mb.tag).

An expression table maps expression name -> {part name: (offset, roll, scale_z[, pivot])}:
offset (x, y, z) in metres, roll in degrees in the face plane (about the head's Y axis) and a
vertical scale, applied in the head's frame (`head`: the head's world matrix) around the part's
centre, or around its top/bottom edge when pivot is "top"/"bottom" (eyelids grow from their
edge). Every expression starts at 0: the game blends them in.
"""
import bpy  # noqa: F401 - first: outside Blender, importing bpy is what registers mathutils
from mathutils import Vector

from stylekit.geo import R, S, T


def add_expressions(obj, head, expressions):
    """Add a shape key per expression, moving the tagged face parts (see MeshBuilder.tag).
    Meshes without tagged parts (e.g. the voxel style's rebuilt mesh) get none."""
    if "parts" not in obj:
        return
    me = obj.data
    names = obj["parts"].split(",")
    part_of = me.attributes["part"].data
    verts_of = {}
    for poly in me.polygons:
        name = names[part_of[poly.index].value]
        if name:
            verts_of.setdefault(name, set()).update(poly.vertices)
    inv = head.inverted()
    obj.shape_key_add(name="Basis", from_mix=False)
    for expr, spec in expressions.items():
        key = obj.shape_key_add(name=expr, from_mix=False)
        key.value = 0.0  # neutral by default; the game (or the preview) turns expressions on
        for part, (offset, roll, scale_z, *pivot) in spec.items():
            idx = verts_of.get(part)
            if not idx:  # e.g. the toon outline has no hull on small parts
                continue
            local = [inv @ me.vertices[i].co for i in idx]
            c = sum(local, Vector()) / len(local)
            if pivot:
                c.z = max(p.z for p in local) if pivot[0] == "top" else min(p.z for p in local)
            m = head @ T(*offset) @ T(*c) @ R("Y", roll) @ S(1, 1, scale_z) @ T(*(-c)) @ inv
            for i in idx:
                key.data[i].co = m @ me.vertices[i].co
