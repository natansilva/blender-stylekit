"""Toon style — cel shading with inverted-hull outlines.

Shading: Diffuse → Shader to RGB → constant colour ramp (3 bands) × vertex colour, emitted.
Shader to RGB is EEVEE-only and is not exported by glTF: in Godot the toon shader in
stylekit/godot does the same, with the same ToonSettings (stylekit.godot.install writes them).
One toon look per .blend: the materials are shared by name, so building with other settings
when they already exist raises ValueError.
Outline: a second object with a copy of the mesh, normals reversed and pushed out by a fixed
thickness in metres (Displace), with a back-face-culled dark material. It casts no shadow,
skips faces flagged "fine" (they would vanish under the shell), takes each face's "outline"
factor through a vertex group, and is tagged obj["outline"] so metrics can count it apart.
"""
import bpy  # first: outside Blender, importing bpy is what registers bmesh and mathutils

# isort: split
import bmesh

from stylekit.materials import material_map
from stylekit.toon_settings import ToonSettings

__all__ = ["Toon", "ToonSettings"]

_TOL = 1e-6  # colour ramp and socket values are stored as float32


class Toon:
    def __init__(self, palette, emissive_table, no_outline=(), detail=2.0, subdiv_add=1, noise_mult=0.35,
                 settings=None):
        """`no_outline`: name prefixes of objects without an outline (e.g. terrain).
        `settings`: the ToonSettings (defaults when None)."""
        self.settings = settings or ToonSettings()
        self.palette = palette
        self.emissive_table = emissive_table
        self.no_outline = tuple(no_outline)
        self.mb_kwargs = {"detail": detail, "subdiv_add": subdiv_add, "noise_mult": noise_mult}

    def toon_material(self):
        if "SK_Toon" in bpy.data.materials:
            mat = bpy.data.materials["SK_Toon"]
            ramp = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeValToRGB"), None)
            stops = [(el.position, el.color[0]) for el in ramp.color_ramp.elements] if ramp else []
            if len(stops) != len(self.settings.bands) or any(
                    abs(a - c) > _TOL or abs(b - d) > _TOL for (a, b), (c, d) in zip(stops, self.settings.bands)):
                raise ValueError(f"SK_Toon already exists with other bands {stops}; one toon look per .blend")
            return mat
        mat = bpy.data.materials.new("SK_Toon")
        nt = mat.node_tree
        nt.nodes.clear()
        diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
        to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        els = ramp.color_ramp.elements
        while len(els) < len(self.settings.bands):
            els.new(0.5)
        for el, (pos, k) in zip(els, self.settings.bands):
            el.position = pos
            el.color = (k, k, k, 1.0)
        col = nt.nodes.new("ShaderNodeVertexColor")
        col.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        emit = nt.nodes.new("ShaderNodeEmission")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        sock = {s.identifier: s for s in mix.inputs}
        nt.links.new(diffuse.outputs["BSDF"], to_rgb.inputs["Shader"])
        nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(col.outputs["Color"], sock["A_Color"])
        nt.links.new(ramp.outputs["Color"], sock["B_Color"])
        result = next(s for s in mix.outputs if s.identifier == "Result_Color")
        nt.links.new(result, emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        return mat

    def outline_material(self):
        color = self.palette.rgb(self.settings.outline_color)
        if "SK_Outline" in bpy.data.materials:
            mat = bpy.data.materials["SK_Outline"]
            emit = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeEmission"), None)
            have = tuple(emit.inputs["Color"].default_value)[:3] if emit else ()
            if len(have) != 3 or any(abs(a - b) > _TOL for a, b in zip(have, color)):
                raise ValueError(f"SK_Outline already exists with another colour {have}; one toon look per .blend")
            return mat
        mat = bpy.data.materials.new("SK_Outline")
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (*color, 1.0)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        return mat

    def finish(self, mb, name):
        mats = material_map(self.toon_material(), self.emissive_table, self.palette)
        obj = mb.finish(name, mats, smooth=True)
        if name.startswith(self.no_outline):
            return [obj]
        hull = self.outline_hull(obj, f"{name}_outline")
        return [obj, hull] if hull else [obj]

    def outline_hull(self, obj, name):
        """The outline object `name` for `obj` (None when every face is "fine")."""
        me = obj.data.copy()
        me.name = name
        bm = bmesh.new()
        bm.from_mesh(me)
        fine = bm.faces.layers.int.get("fine")
        if fine is not None:  # small parts (fingers, eyelids, mouth) get no outline
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[fine]], context="FACES")
        if not bm.faces:
            bm.free()
            bpy.data.meshes.remove(me)
            return None
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.clear()
        me.materials.append(self.outline_material())
        for p in me.polygons:
            p.material_index = 0
        hull = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(hull)
        group = hull.vertex_groups.new(name="outline")
        scale = me.attributes["outline"].data
        weight = {}
        for poly in me.polygons:
            for v in poly.vertices:
                weight[v] = min(weight.get(v, 1.0), scale[poly.index].value)
        for v, w in weight.items():
            group.add([v], w, "REPLACE")
        push = hull.modifiers.new("Outline", "DISPLACE")
        push.direction = "NORMAL"
        push.mid_level = 0.0
        push.strength = -self.settings.outline  # normals point inwards now, so negative pushes the shell out
        push.vertex_group = "outline"
        hull.visible_shadow = False
        hull["outline"] = True
        hull["parts"] = obj["parts"]  # so facial shape keys can be added to the outline too
        return hull
