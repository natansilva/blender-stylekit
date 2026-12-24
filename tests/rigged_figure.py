"""A small rigged arm with a roughened skin and one action, for the determinism and export tests.

    python tests/rigged_figure.py <out.glb>    # also prints the fingerprint of the mesh
"""
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from figure import style

from stylekit.geo import MeshBuilder
from stylekit.rig import add_action, build_armature
from stylekit.sculpt import limb, roughen
from stylekit.skin import Skin, blend

BONES = {"upper": (None, Vector((0, 0, 0)), Vector((0, 0, 0.3))), "lower": ("upper", Vector((0, 0, 0.3)), Vector((0, 0, 0.6)))}
HEXAGON = [(1, 0), (0.5, 0.9), (-0.5, 0.9), (-1, 0), (-0.5, -0.9), (0.5, -0.9)]


def build_arm(action_name="bend"):
    st = style("atlas")
    mb = MeshBuilder(st.palette, **st.mb_kwargs)
    skin = Skin(mb, BONES)
    verts = limb(mb, [((0, 0, z), 0.05, 0.05) for z in (0, 0.25, 0.35, 0.6)], HEXAGON, "skin")
    roughen(verts, 0.01)
    skin.bind(verts, lambda co: blend(co.z, 0.25, 0.35, "upper", "lower"))
    mesh = st.finish(mb, "arm")[0]
    armature = build_armature("Rig", BONES)
    skin.attach(mesh, armature)
    elbow = Matrix.Translation((0, 0, 0.3))
    action = add_action(armature, action_name, 0.5, lambda t: {"lower": elbow @ Matrix.Rotation(t, 4, "X") @ elbow.inverted()})
    return [armature, mesh], action


if __name__ == "__main__":
    from stylekit.godot.export import export_rigged_glb
    from stylekit.tools.fingerprint import fingerprint

    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects, _ = build_arm()
    export_rigged_glb(sys.argv[1], objects)
    print("FINGERPRINT", fingerprint(objects[1]))
