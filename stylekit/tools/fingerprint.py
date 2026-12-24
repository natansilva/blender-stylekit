"""Geometry fingerprint of a built scene, to prove a refactor did not change the output.

Usage (on any .blend):
    blender --background --factory-startup scene.blend \
        --python /path/to/blender-stylekit/stylekit/tools/fingerprint.py -- /abs/path/fingerprint.json
or from Python: `from stylekit.tools.fingerprint import fingerprint` (one object -> sha256).

Writes {object name: sha256}. Each face is described by its vertex positions (starting at the
smallest), its per-corner "Col" colours and UVs, its role/fine/part/outline layers, material
slot and smoothing, and the positions of its vertices in every shape key; the list of faces is
sorted before hashing. So the hash covers the whole result but not the order of the elements,
which Blender's bevel can change between builds when pieces overlap exactly. Object-level data
(obj["parts"], modifier settings, vertex group weights per corner, with the bone's name in rigged meshes)
is included too. Actions aren't.
"""
import hashlib
import json
import sys

import bpy

LAYERS = ("role", "fine", "part", "outline")


def _r(values, nd=4):
    return tuple(round(v, nd) + 0.0 for v in values)  # + 0.0 turns -0.0 into 0.0


def _setting(value):
    return value.name if isinstance(value, bpy.types.ID) else str(value)  # str() of an ID has its memory address


def fingerprint(obj):
    me = obj.data
    rigged = any(m.type == "ARMATURE" for m in obj.modifiers)
    col = me.color_attributes["Col"].data if "Col" in me.color_attributes else None
    keys = me.shape_keys.key_blocks if me.shape_keys else []
    layers = [(n, me.attributes[n].data) for n in LAYERS if n in me.attributes]
    faces = []
    for p in me.polygons:
        ids = list(p.loop_indices)
        first = min(range(len(ids)), key=lambda i: _r(me.vertices[me.loops[ids[i]].vertex_index].co))
        ids = ids[first:] + ids[:first]
        corners = []
        for i in ids:
            v = me.loops[i].vertex_index
            corners.append((
                _r(me.vertices[v].co),
                _r(col[i].color) if col else None,
                tuple(_r(uv.data[i].uv) for uv in me.uv_layers),
                tuple(_r(k.data[v].co) for k in keys),
                tuple((obj.vertex_groups[g.group].name, round(g.weight, 5) + 0.0) if rigged else round(g.weight, 5) + 0.0
                      for g in me.vertices[v].groups),
            ))
        slot = obj.material_slots[p.material_index].material if obj.material_slots else None
        faces.append((tuple(corners), tuple(round(d[p.index].value, 5) + 0.0 for _, d in layers),
                      slot.name if slot else None, p.use_smooth))
    faces.sort(key=repr)
    h = hashlib.sha256(repr(faces).encode())
    h.update(repr((obj.get("parts"), [k.name for k in keys], [k.value for k in keys])).encode())
    for m in obj.modifiers:
        h.update(repr((m.type, {p.identifier: _setting(getattr(m, p.identifier)) for p in m.bl_rna.properties
                                 if not p.is_readonly and p.identifier not in ("name", "show_expanded")})).encode())
    return h.hexdigest()


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    result = {o.name: fingerprint(o) for o in sorted(bpy.data.objects, key=lambda o: o.name) if o.type == "MESH"}
    with open(out, "w") as f:
        json.dump(result, f, indent=1, sort_keys=True)
    print("FINGERPRINT", len(result), "objects ->", out)


if __name__ == "__main__":
    main()
