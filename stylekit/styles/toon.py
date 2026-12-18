"""Style 5 — toon/cel shading with inverted-hull outlines.

Shading: Diffuse → Shader to RGB → constant colour ramp (3 bands) × vertex colour, emitted.
Shader to RGB is EEVEE-only and is not exported by glTF: in Godot the toon shader in
stylekit/godot does the same (keep BANDS and the outline settings in step with it).
Outline: a second object with a copy of the mesh, normals reversed and pushed out by a fixed
thickness in metres (Displace), with a back-face-culled dark material. It casts no shadow,
skips faces flagged "fine" (they would vanish under the shell), takes each face's "outline"
factor through a vertex group, and is tagged obj["outline"] so metrics can count it apart.
"""
import bmesh
import bpy

from stylekit.materials import material_map

BANDS = [(0.0, 0.45), (0.22, 0.75), (0.6, 1.0)]  # (light level, brightness multiplier)
OUTLINE = 0.02  # metres, the same at every camera distance
OUTLINE_COLOR = "#2B1D16"


class Toon:
    def __init__(self, palette, emissive_table, no_outline=(), detail=2.0, subdiv_add=1, noise_mult=0.35):
        """`no_outline`: name prefixes of objects without an outline (e.g. terrain)."""
        self.palette = palette
        self.emissive_table = emissive_table
        self.no_outline = tuple(no_outline)
        self.mb_kwargs = {"detail": detail, "subdiv_add": subdiv_add, "noise_mult": noise_mult}

    def toon_material(self):
        if "S5_Toon" in bpy.data.materials:
            return bpy.data.materials["S5_Toon"]
        mat = bpy.data.materials.new("S5_Toon")
        nt = mat.node_tree
        nt.nodes.clear()
        diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
        to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        els = ramp.color_ramp.elements
        while len(els) < len(BANDS):
            els.new(0.5)
        for el, (pos, k) in zip(els, BANDS):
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
        if "S5_Outline" in bpy.data.materials:
            return bpy.data.materials["S5_Outline"]
        mat = bpy.data.materials.new("S5_Outline")
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (*self.palette.rgb(OUTLINE_COLOR), 1.0)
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
        push.strength = -OUTLINE  # normals point inwards now, so negative pushes the shell out
        push.vertex_group = "outline"
        hull.visible_shadow = False
        hull["outline"] = True
        hull["parts"] = obj["parts"]  # so facial shape keys can be added to the outline too
        return hull
