"""Armatures described in code, posed with analytic IK and keyed into actions.

A pose is a dict {bone: matrix}, where the matrix moves the bone from its rest place to its posed
place, both in armature space. Working in one space keeps hands on props and feet on the ground
without constraints, which glTF can't export.
"""
import bpy
from mathutils import Matrix, Vector

FPS = 30


def build_armature(name, bones):
    """`bones`: {name: (parent or None, head, tail)}, parents first. Bones pointing up keep the model's
    axes in Godot (x = x, y = up, z = forward)."""
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, (parent, head, tail) in bones.items():
        eb = data.edit_bones.new(bone)
        eb.head, eb.tail, eb.roll = head, tail, 0.0
        if parent:
            eb.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return obj


def parent_to_bone(obj, armature, bone):
    """Attach a rigid prop to a bone, keeping it where it was modelled."""
    world = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = armature, "BONE", bone
    bpy.context.view_layer.update()
    obj.matrix_world = world


def basis(forward, side):
    """Rotation whose x axis is `forward` and whose z axis is as close to `side` as possible."""
    x = Vector(forward).normalized()
    y = Vector(side).cross(x).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def move(rest_origin, rest_basis, origin, new_basis):
    """Matrix taking a frame at rest to a new frame."""
    rotation = (new_basis @ rest_basis.transposed()).to_4x4()
    return Matrix.Translation(origin) @ rotation @ Matrix.Translation(-Vector(rest_origin))


def two_bone_ik(rest, root, target, pole):
    """Pose a limb. `rest`: its (root, middle, end) joints at rest, slightly bent; `pole`: direction the
    middle joint points to. Returns the matrices of both bones; an unreachable target is approached."""
    a, b, c = (Vector(p) for p in rest)
    root, target = Vector(root), Vector(target)
    upper, lower = (b - a).length, (c - b).length
    line = target - root
    reach = min(max(line.length, abs(upper - lower) + 1e-4), (upper + lower) * 0.999)
    line.normalize()
    side = Vector(pole) - line * line.dot(Vector(pole))
    side.normalize()
    along = (upper * upper - lower * lower + reach * reach) / (2.0 * reach)
    middle = root + line * along + side * max(upper * upper - along * along, 0.0) ** 0.5
    end = root + line * reach

    rest_line = (c - a).normalized()
    rest_side = (b - a) - rest_line * rest_line.dot(b - a)
    rest_normal, normal = rest_line.cross(rest_side), line.cross(side)
    return (move(a, basis(b - a, rest_normal), root, basis(middle - root, normal)),
            move(b, basis(c - b, rest_normal), middle, basis(end - middle, normal)))


def add_action(armature, name, duration, pose_at, step=1):
    """Key `pose_at(t)`, t from 0 to 1, over `duration` seconds. A name ending in "-loop" loops in Godot.
    Bones missing from a pose follow their parent. Sets the frame rate of the scene to FPS."""
    bpy.context.scene.render.fps = FPS
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    armature.animation_data_create().action = action
    frames = round(duration * FPS)
    previous = {}
    for frame in sorted({*range(0, frames, step), frames}):
        pose = pose_at(frame / frames)
        posed = {}
        for pb in armature.pose.bones:  # parents come first
            rest, parent = pb.bone.matrix_local, pb.parent
            parent_move = posed[parent.name] if parent else Matrix()
            posed[pb.name] = pose.get(pb.name, parent_move)
            local = rest.inverted() @ parent_move.inverted() @ posed[pb.name] @ rest
            location, rotation, _ = local.decompose()
            if pb.name in previous and previous[pb.name].dot(rotation) < 0.0:
                rotation.negate()  # same rotation, but interpolated the short way
            previous[pb.name] = rotation
            pb.location, pb.rotation_quaternion = location, rotation
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
    armature.animation_data.action = None
    for pb in armature.pose.bones:
        pb.matrix_basis = Matrix()
    return action
