"""Golden tests: exact geometry of every MeshBuilder primitive in each style, the material node
graphs and the atlas pixels, compared with tests/golden.json. They lock current behaviour so
refactors can't change the output unnoticed. After an intended change, regenerate with
    STYLEKIT_UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py
and review the diff of golden.json.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
import pytest
from figure import EMISSIVE, palette
from mathutils import Vector

from stylekit.geo import MeshBuilder, R, S, T, oval
from stylekit.materials import material_map, vertex_color
from stylekit.styles.atlas import Atlas
from stylekit.styles.toon import Toon
from stylekit.tools.fingerprint import fingerprint

GOLDEN = Path(__file__).with_name("golden.json")
UPDATE = os.environ.get("STYLEKIT_UPDATE_GOLDEN") == "1"


def _all_primitives(mb):
    """One of each primitive and option, placed apart so no two pieces overlap exactly."""
    mb.box((0.4, 0.3, 0.5), T(0, 0, 0), "wood", chamfer=0.2, taper=0.8)
    mb.box((0.3, 0.3, 0.3), T(1, 0, 0) @ R("Z", 30), "skin", chamfer=0.3, soft=True)
    mb.box((0.2, 0.1, 0.4), T(2, 0, 0), "metal", taper=0.5, taper_y=1.2)
    mb.cyl(0.2, 0.4, T(3, 0, 0), "wood", segs=7, r_top=0.1)
    mb.ico(0.3, T(0, 1, 0.3) @ S(1, 1, 0.7), "skin", subdiv=1, noise=0.2)
    mb.lathe([(0.0, 0.0), (0.3, 0.1), (0.25, 0.4), (0.0, 0.5)], T(1, 1, 0), ["wood", "metal", "wood"], segs=9)
    mb.lathe([(0.2, 0.0), (0.2, 0.1)], T(2, 1, 0), "metal", segs=8)
    mb.prism([(-0.3, 0), (0.3, 0), (0, 0.4)], 0.5, T(3, 1, 0), "wood")
    n = mb._segs(8)
    mb.rings([oval(0, 0, 0.2, 0.15, n), oval(0, 0.3, 0.25, 0.18, n, droop=0.05)], T(0, 2, 0), "hair", ragged=0.03)
    mb.tube([Vector((1, 2, 0)), Vector((1.2, 2.1, 0.3)), Vector((1.1, 2.3, 0.6))], [0.08, (0.07, 0.03), 0.05], T(),
            "skin", n=6, ref=Vector((0, 0, 1)))
    with mb.outline_scale(0.4), mb.tag("horn"):
        mb.claw(Vector((2, 2, 0)), Vector((0.3, 0, 1)), Vector((0, 0, 0.4)), 0.3, 0.05, T(), "metal", fine=False)
    with mb.tag("lamp"):
        mb.cyl(0.05, 0.1, T(3, 2, 0), "glow", mat="glow")


def _material_graph(mat):
    nodes = sorted(mat.node_tree.nodes, key=lambda n: (n.bl_idname, n.name))
    desc = []
    for n in nodes:
        inputs = {}
        for s in n.inputs:
            v = getattr(s, "default_value", None)
            if v is not None and not s.is_linked:
                inputs[s.identifier] = [round(x, 5) for x in v] if hasattr(v, "__len__") else round(float(v), 5)
        extra = {k: str(getattr(n, k)) for k in ("layer_name", "interpolation", "data_type", "blend_type") if hasattr(n, k)}
        if n.bl_idname == "ShaderNodeValToRGB":
            extra["ramp"] = [(round(e.position, 5), [round(c, 5) for c in e.color]) for e in n.color_ramp.elements]
            extra["ramp_interp"] = n.color_ramp.interpolation
        desc.append((n.bl_idname, inputs, extra))
    links = sorted((lk.from_node.bl_idname, lk.from_socket.identifier, lk.to_node.bl_idname, lk.to_socket.identifier)
                   for lk in mat.node_tree.links)
    return {"nodes": desc, "links": links, "backface": mat.use_backface_culling}


def _current():
    pal = palette()
    out = {}
    for label, make in (("atlas", lambda: Atlas(pal, EMISSIVE, organic={"skin"})), ("toon", lambda: Toon(pal, EMISSIVE))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        st = make()
        mb = MeshBuilder(pal, seed=7, **st.mb_kwargs)
        _all_primitives(mb)
        for obj in st.finish(mb, "golden"):
            out[f"{label}:{obj.name}"] = fingerprint(obj)
        for mat in bpy.data.materials:
            out[f"{label}:material:{mat.name}"] = hashlib.sha256(json.dumps(_material_graph(mat)).encode()).hexdigest()
        if label == "atlas":
            out["atlas:image"] = hashlib.sha256(json.dumps([round(p, 5) for p in st.atlas_image().pixels]).encode()).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mb = MeshBuilder(pal, jitter=0.07, seed=3, detail=1.5, subdiv_add=1, noise_mult=0.5, chamfer=0.0, soft=0.3)
    _all_primitives(mb)
    out["plain:jitter_detail_soft"] = fingerprint(mb.finish("plain", material_map(vertex_color("Plain"), EMISSIVE, pal)))
    out["plain:material:Plain"] = hashlib.sha256(json.dumps(_material_graph(bpy.data.materials["Plain"])).encode()).hexdigest()
    return out


def test_golden():
    current = _current()
    if UPDATE or not GOLDEN.exists():
        GOLDEN.write_text(json.dumps(current, indent=1, sort_keys=True) + "\n")
        pytest.skip("golden.json written")
    golden = json.loads(GOLDEN.read_text())
    changed = sorted(k for k in golden.keys() | current.keys() if golden.get(k) != current.get(k))
    assert not changed, f"output changed for: {changed}"
