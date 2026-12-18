"""A small test figure exercising every MeshBuilder feature the styles depend on.

Also runnable on its own (used by the determinism test, one process per build):
    python tests/figure.py <atlas|toon> <out.json>
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stylekit.geo import MeshBuilder, T
from stylekit.palette import Palette
from stylekit.styles.atlas import Atlas
from stylekit.styles.toon import Toon

BASE = {"wood": "#8A5E3B", "metal": "#4A4A50", "skin": "#D9A57E", "hair": "#3B2A1E", "glow": "#FFB45A"}
TONED = {"wood": (0.75, 1.15), "skin": (0.84, 1.07)}
EMISSIVE = {"glow": ("glow", 4.0)}
HEAD_SCALE = 0.35


def palette():
    return Palette(BASE, TONED)


def style(name, pal=None):
    pal = pal or palette()
    return Atlas(pal, EMISSIVE, organic={"skin"}) if name == "atlas" else Toon(pal, EMISSIVE)


def build(st, name="figure"):
    """Body (chamfered), lamp (emissive), head (soft, thin outline), a tagged brow and a fine claw."""
    mb = MeshBuilder(st.palette, seed=1, **st.mb_kwargs)
    mb.box((0.5, 0.4, 0.6), T(), "wood", chamfer=0.2)
    mb.cyl(0.05, 0.2, T(-0.2, 0, 0.6), "glow", mat="glow")
    with mb.outline_scale(HEAD_SCALE):
        mb.box((0.24, 0.24, 0.24), T(0.1, 0, 0.6), "skin", chamfer=0.3, soft=True)
        with mb.tag("brow"):
            mb.box((0.1, 0.03, 0.03), T(0.1, -0.13, 0.75), "hair", fine=True)
    mb.claw(Vector((0.2, 0, 0.3)), Vector((1, 0, 0.2)), Vector((0, 0, 0.3)), 0.15, 0.03, T(), "metal")
    return st.finish(mb, name)


if __name__ == "__main__":
    from stylekit.tools.fingerprint import fingerprint

    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = build(style(sys.argv[1]))
    with open(sys.argv[2], "w") as f:
        json.dump({o.name: fingerprint(o) for o in objs}, f)
