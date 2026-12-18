"""Blender materials used by the styles. Materials are reused by name, so a scene holds one of
each (the Godot exporter remaps them by these same names)."""
import bpy


def emissive(key: str, color: str, strength: float, palette):
    """Flat emission material "Emit_<key>" in a palette colour (lights, glowing eyes)."""
    name = f"Emit_{key}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*palette.rgb(color), 1.0)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def vertex_color(name: str, roughness: float = 0.85):
    """Principled BSDF whose base colour comes from the "Col" colour attribute."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def material_map(base, emissive_table: dict, palette) -> dict:
    """Material key -> material: "base" plus one emissive per entry of
    `emissive_table` (key -> (palette colour, strength))."""
    return {"base": base, **{k: emissive(k, c, s, palette) for k, (c, s) in emissive_table.items()}}
