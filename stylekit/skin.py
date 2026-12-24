"""Skin weights and per-face colours for meshes made with stylekit's MeshBuilder.

The weights are written to the bmesh while the shapes are created, so they survive the reordering
and triangulation of MeshBuilder.finish.
"""


class Skin:
    def __init__(self, mb, bones):
        """Create it before the first shape: adding a layer invalidates existing vertex references."""
        self.bones = list(bones)
        self.layer = mb.bm.verts.layers.deform.verify()

    def bind(self, verts, weights):
        """`weights`: a bone name, a {bone: weight} dict, or a function from a vertex position to either."""
        for v in verts:
            spec = weights(v.co) if callable(weights) else weights
            for bone, weight in ({spec: 1.0} if isinstance(spec, str) else spec).items():
                if weight > 0.0:
                    v[self.layer][self.bones.index(bone)] = weight
        return verts

    def attach(self, obj, armature):
        """Name the vertex groups of the finished mesh and make the armature deform it. Not for the toon outline
        hull, whose own vertex group would take the first bone's weights; in Godot the outline is a material."""
        if obj.vertex_groups:
            raise ValueError(f"{obj.name} already has vertex groups, so the weights would go to the wrong bones")
        for bone in self.bones:
            obj.vertex_groups.new(name=bone)
        obj.parent = armature
        obj.modifiers.new("Armature", "ARMATURE").object = armature


def blend(value, start, end, a, b):
    """Weights going from bone `a` at `start` to bone `b` at `end`."""
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return {a: 1.0 - t, b: t}


def bind_rest(mb, skin, weights):
    """Bind every vertex that has no bones yet."""
    skin.bind([v for v in mb.bm.verts if not v[skin.layer].keys()], weights)


def repaint(mb, verts, role_at):
    """Recolour the faces of `verts`: `role_at(centre, normal)` gives a palette role, or None to keep it.
    Unlike MeshBuilder.paint, it keeps the material, the tag and the outline of each face."""
    _repaint_faces(mb, mb._faces_of(verts), role_at)


def recolour(mb, role, role_at):
    """Like repaint, for all the faces of a role."""
    index = mb.palette.index(role)
    _repaint_faces(mb, [f for f in mb.bm.faces if f[mb.role] == index], role_at)


def _repaint_faces(mb, faces, role_at):
    for face in faces:
        face.normal_update()
        role = role_at(face.calc_center_median(), face.normal)
        if role:
            face[mb.role] = mb.palette.index(role)
            for loop in face.loops:
                loop[mb.col] = (*mb.palette.rgb(role), 1.0)
