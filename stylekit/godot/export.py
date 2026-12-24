"""Export stylekit meshes from Blender to a Godot 4 project (glTF binary + import settings).

What a Godot project needs:
- GLB with vertex colours exported by name ("Col"; the default mode is unreliable), object
  custom properties as extras (Godot reads them as node meta "extras"), shape keys as blend
  shapes; meshes must have no modifiers left, or their shape keys are lost.
- the style's material swapped for an external Godot material, set in the first .import
  (Godot owns the file afterwards), with auto-LOD off (it decimated distant meshes) and
  tangents only for meshes with UVs;
- the palette atlas imported lossless, without mipmaps and with detect_3d off (VRAM
  compression blotched the palette once);
- for the toon style, the outline thickness of each vertex in the alpha of "Col".
"""
import json
import math
import os

import bpy
from mathutils import Vector


def godot_vec(v):
    """Blender Z-up -> Godot Y-up (the same conversion the glTF exporter does)."""
    return [v.x, v.z, -v.y]


def write_outline_alpha(obj):
    """Alpha of "Col" = outline scale of the vertex: the smallest "outline" value among its
    non-fine faces (what the Blender hull does), 0 when only fine faces use it. Written per
    vertex so the split corners of one vertex all move together and the shell doesn't crack."""
    me = obj.data
    fine = me.attributes["fine"].data
    scale = me.attributes["outline"].data
    values = {}
    for poly in me.polygons:
        if not fine[poly.index].value:
            for v in poly.vertices:
                values.setdefault(v, []).append(scale[poly.index].value)
    col = me.color_attributes["Col"].data
    for loop in me.loops:
        c = col[loop.index].color
        col[loop.index].color = (c[0], c[1], c[2], min(values.get(loop.vertex_index, [0.0])))


def save_image(image, path):
    """Save a generated image (the palette atlas) as PNG."""
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()


def export_glb(path, objects):
    """Export exactly `objects` (meshes and cameras) to a GLB with the settings Godot needs."""
    objects = list(objects)
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in objects)
    bpy.context.view_layer.objects.active = next(o for o in objects if o.type == "MESH")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True, export_cameras=True, export_lights=False, export_extras=True,
        export_morph=True, export_vertex_color="NAME", export_vertex_color_name="Col", export_image_format="NONE",
        export_animations=False)


def export_rigged_glb(path, objects):
    """Export an armature (first in `objects`), its meshes and every action in the file to a GLB. Modifiers aren't
    applied, which would drop the shape keys; the armature itself is exported as a skin."""
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in objects)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True,
        export_extras=True, export_morph=True, export_skins=True, export_vertex_color="NAME",
        export_vertex_color_name="Col", export_image_format="NONE", export_animations=True,
        export_animation_mode="ACTIONS", export_force_sampling=True)


def discard_rig(objects, actions):
    """Remove an exported model, its armature and `actions`, which the next rigged export would include."""
    armatures = [obj.data for obj in objects if obj.type == "ARMATURE"]
    for obj in objects:
        bpy.data.objects.remove(obj)
    for armature in armatures:
        bpy.data.armatures.remove(armature)
    for action in list(actions):
        bpy.data.actions.remove(action)


def write_lights(scene, path):
    """lights.json for the Godot lights loader: world colour, sun and point lights in Blender
    units (positions already in Godot axes); each point light keeps its "vis" rule."""
    world = scene.world.node_tree.nodes["Background"].inputs
    out = {"world_color": list(world["Color"].default_value)[:3], "world_strength": world["Strength"].default_value,
           "sun": None, "points": []}
    for obj in scene.objects:
        if obj.type != "LIGHT":
            continue
        if obj.data.type == "SUN":
            out["sun"] = {"direction": godot_vec(obj.matrix_world.to_3x3() @ Vector((0, 0, -1))),
                          "color": list(obj.data.color), "strength": obj.data.energy,
                          "angle_deg": math.degrees(obj.data.angle)}
        else:
            out["points"].append({"name": obj.name, "position": godot_vec(obj.matrix_world.to_translation()),
                                  "color": list(obj.data.color), "watts": obj.data.energy,
                                  "radius": obj.data.shadow_soft_size, "vis": obj.get("vis", "all")})
    with open(path, "w") as f:
        json.dump(out, f, indent=2)


def _material_items(materials):
    return ", ".join(f'"{name}": {{"use_external/enabled": true, "use_external/path": "{mat}", '
                     f'"use_external/fallback_path": "{mat}"}}' for name, mat in materials.items())


def _add_import_materials(path, materials):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    missing = {name: mat for name, mat in materials.items() if f'"{name}": {{' not in text}
    if not missing:
        return
    items = _material_items(missing)
    for opening, new in (('"materials": {', items), ("_subresources={", f'"materials": {{{items}}}')):
        before, found, after = text.partition(opening)
        if found:
            comma = "" if after.lstrip().startswith("}") else ", "
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(before + found + new + comma + after)
            return
    raise ValueError(f"{path}: no _subresources to add {', '.join(missing)} to; delete the file to write it again")


def write_glb_import(glb_path, res_path, materials, tangents):
    """First .import of a GLB. Godot owns the file afterwards: if it exists, it only gets the materials it doesn't
    mention yet, which Godot would otherwise ignore without a warning.
    `materials`: Blender material name -> res:// path of the external Godot material."""
    path = glb_path + ".import"
    if os.path.exists(path):
        _add_import_materials(path, materials)
        return
    items = _material_items(materials)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f'[remap]\n\nimporter="scene"\nimporter_version=1\ntype="PackedScene"\n\n[deps]\n\n'
                f'source_file="{res_path}"\n\n[params]\n\nmeshes/generate_lods=false\n'
                f'meshes/ensure_tangents={"true" if tangents else "false"}\n'
                f'_subresources={{"materials": {{{items}}}}}\n')


def write_atlas_import(png_path, res_path):
    """First .import of the palette atlas: lossless, no mipmaps, no VRAM compression."""
    path = png_path + ".import"
    if os.path.exists(path):
        return
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\n'
                f'source_file="{res_path}"\n\n[params]\n\n'
                'compress/mode=0\nmipmaps/generate=false\ndetect_3d/compress_to=0\n')
