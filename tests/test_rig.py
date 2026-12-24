import math
from itertools import pairwise

import bpy
import pytest
from mathutils import Matrix, Vector

from stylekit.rig import FPS, add_action, build_armature, parent_to_bone, two_bone_ik

LEG = (Vector((0, 0, 1)), Vector((0, -0.02, 0.5)), Vector((0, 0, 0)))
BONES = {"upper": (None, Vector((0, 0, 0)), Vector((0, 0, 0.3))), "lower": ("upper", Vector((0, 0, 0.3)), Vector((0, 0, 0.6)))}


def test_ik_reaches_the_target_and_bends_to_the_pole():
    target = Vector((0.1, -0.3, 0.3))
    upper, lower = two_bone_ik(LEG, LEG[0], target, (0, -1, 0))
    assert (lower @ LEG[2] - target).length < 1e-5
    knee = upper @ LEG[1]
    assert (knee - lower @ LEG[1]).length < 1e-5  # the two bones stay joined
    assert (knee - (LEG[0] + target) / 2).y < 0


def test_ik_approaches_an_unreachable_target():
    _, lower = two_bone_ik(LEG, LEG[0], (0, 0, -5), (0, -1, 0))
    foot = lower @ LEG[2]
    assert foot.z == pytest.approx(0, abs=0.01) and foot.xy.length < 1e-4


def test_action_poses_the_bones_and_leaves_the_rest_pose():
    armature = build_armature("Rig", BONES)

    def bend(t):
        return {"upper": Matrix.Rotation(math.pi / 2 * t, 4, "X")}
    action = add_action(armature, "bend", 0.5, bend)
    assert tuple(action.frame_range) == (0, 0.5 * FPS)
    assert all(pb.matrix_basis == Matrix() for pb in armature.pose.bones)
    armature.animation_data.action = action
    bpy.context.scene.frame_set(round(0.5 * FPS))
    # the lower bone isn't in the pose, so it follows its parent
    assert (armature.pose.bones["lower"].tail - Vector((0, -0.6, 0))).length < 1e-4


def test_full_turn_never_takes_the_long_way():
    armature = build_armature("Rig", BONES)
    armature.animation_data_create().action = add_action(
        armature, "turn", 1.0, lambda t: {"upper": Matrix.Rotation(2 * math.pi * t, 4, "Z")})
    turns = []
    for frame in range(FPS + 1):
        bpy.context.scene.frame_set(frame)
        turns.append(armature.pose.bones["upper"].rotation_quaternion.copy())
    assert all(a.dot(b) > 0.9 for a, b in pairwise(turns))


def test_prop_on_a_bone_stays_where_it_was():
    armature = build_armature("Rig", BONES)
    prop = bpy.data.objects.new("prop", None)
    bpy.context.scene.collection.objects.link(prop)
    prop.location = (0.1, 0.2, 0.5)
    bpy.context.view_layer.update()
    parent_to_bone(prop, armature, "lower")
    bpy.context.view_layer.update()
    assert (prop.matrix_world.translation - Vector((0.1, 0.2, 0.5))).length < 1e-5
