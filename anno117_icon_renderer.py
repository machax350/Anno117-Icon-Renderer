# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 machax
"""Anno 117 Icon Renderer v0.1.0 — unofficial companion script.

Requires xormenter/Anno117BlenderTools (original workflow: release v0.9.4).
Select mesh objects in Object Mode, save a .blend, and run this file from
Blender's Text Editor. It uses the add-on's asset preview renderer.
See README.md for usage and limitations. No warranty.
"""
from datetime import datetime
from importlib import import_module
from pathlib import Path
from math import radians
import struct
import traceback

import bpy
from mathutils import Matrix, Vector

# User settings: edit these values before running the script.
SIZE = 128                 # 128, 256, or 512 pixels (square PNG)
ANGLES = (0, 90, 180, 270)  # rotation around the model's world Z axis, in degrees
FILL_ENERGY = 2.0          # supplementary sunlight; set to 0 to disable
ENGINE = "EEVEE"           # add-on preview engine; may fall back to Workbench


def find_renderer():
    """Locate the active extension; its package prefix can vary by installation."""
    for addon in bpy.context.preferences.addons:
        name = addon.module
        if name.split(".")[-1] != "anno117_tools":
            continue
        try:
            module = import_module(name + ".bridge.library.cache_blend_writer")
        except ImportError as exc:
            raise RuntimeError("Cannot load the Anno 117 Blender Tools preview renderer.") from exc
        if (callable(getattr(module, "_render_preview", None))
                and callable(getattr(module, "_apply_preview", None))
                and hasattr(module, "PREVIEW_SIZE")):
            return module
        raise RuntimeError("The add-on preview interface is incompatible. Try release v0.9.4.")
    raise RuntimeError("Enable Anno 117 Blender Tools before running this script.")


def validate_settings():
    if type(SIZE) is not int or SIZE not in (128, 256, 512):
        raise ValueError("SIZE must be 128, 256, or 512.")
    if (not ANGLES or any(type(a) is not int or not 0 <= a < 360 for a in ANGLES)
            or len(set(ANGLES)) != len(ANGLES)):
        raise ValueError("ANGLES must contain unique integers from 0 to 359.")
    if not isinstance(FILL_ENERGY, (int, float)) or not 0 <= FILL_ENERGY <= 10:
        raise ValueError("FILL_ENERGY must be between 0 and 10.")
    if ENGINE not in ("EEVEE", "WORKBENCH"):
        raise ValueError("ENGINE must be EEVEE or WORKBENCH.")


def png_is_rgba(path, size):
    try:
        with path.open("rb") as fh:
            head = fh.read(29)
        if len(head) != 29 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
            return False
        width, height = struct.unpack(">II", head[16:24])
        return (width, height) == (size, size) and head[25] == 6
    except OSError:
        return False


def notify(title, lines, icon="INFO"):
    def draw(self, context):
        for line in lines:
            self.layout.label(text=str(line))
    bpy.context.window_manager.popup_menu(draw, title=title, icon=icon)


def generate_icons(writer=None, show_popup=True):
    """Render selected mesh copies, then restore the scene and add-on globals."""
    validate_settings()
    ctx = bpy.context
    win = ctx.window
    if win is None:
        raise RuntimeError("Run this script from a Blender window.")
    if ctx.mode != "OBJECT":
        raise RuntimeError("Switch to Object Mode first.")
    if not bpy.data.filepath:
        raise RuntimeError("Save the .blend file first (File > Save As).")
    selection = [obj for obj in ctx.selected_objects if obj.type == "MESH" and obj.visible_get()]
    if not selection:
        raise RuntimeError("Select one or more mesh objects to include in the icon.")
    if writer is None and bpy.app.version < (5, 3, 0):
        raise RuntimeError("Blender 5.3 or newer is required by Anno 117 Blender Tools v0.9.4.")
    writer = writer or find_renderer()
    scene = ctx.scene
    old_world = scene.world
    render = scene.render
    old_settings = (scene.camera, render.engine, render.resolution_x, render.resolution_y,
                    render.filepath, scene.display.shading.color_type, render.resolution_percentage, render.image_settings.file_format,
                    render.image_settings.color_mode, render.image_settings.color_depth,
                    render.film_transparent, render.use_file_extension,
                    render.use_compositing, render.use_sequencer)
    old_objects = {obj.as_pointer() for obj in scene.objects}
    old_visibility = [(obj, obj.hide_render, obj.hide_viewport) for obj in scene.objects]
    old_selected = list(ctx.selected_objects)
    old_active = ctx.view_layer.objects.active
    old_cameras = {d.as_pointer() for d in bpy.data.cameras}
    old_lights = {d.as_pointer() for d in bpy.data.lights}
    depsgraph = ctx.evaluated_depsgraph_get()
    out_dir = Path(bpy.data.filepath).parent / ("icon_previews_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    out_dir.mkdir(parents=True, exist_ok=False)
    old_size = writer.PREVIEW_SIZE
    old_apply_preview = writer._apply_preview
    world = None
    fill_data = None
    collection = None
    copies = []
    meshes = []
    written = []
    try:
        world = bpy.data.worlds.new("ANNO_ICON_TEMP_WORLD")
        world.use_nodes = True
        background = world.node_tree.nodes.get("Background")
        if background:
            background.inputs["Color"].default_value = (0.05, 0.05, 0.05, 1.0)
            background.inputs["Strength"].default_value = 1.0
        scene.world = world
        collection = bpy.data.collections.new("ANNO_ICON_TEMP_MODELS")
        scene.collection.children.link(collection)
        collection.asset_mark()

        fill_data = bpy.data.lights.new("ICON_FILL_DATA", type="SUN")
        fill_data.energy = FILL_ENERGY
        fill_data.color = (1.0, 1.0, 1.0)
        fill_data.angle = radians(25.0)
        if hasattr(fill_data, "use_shadow"):
            fill_data.use_shadow = False
        fill = bpy.data.objects.new("ICON_FILL_LIGHT", fill_data)
        collection.objects.link(fill)
        fill.rotation_euler = Vector((-1.0, 1.0, -0.35)).to_track_quat("-Z", "Y").to_euler()

        for src in selection:
            evaluated = src.evaluated_get(depsgraph)
            matrix = evaluated.matrix_world.copy()
            # Persistent objects must reference original material datablocks, not
            # dependency-graph copies that can be invalidated on the next update.
            materials = [slot.material.original if slot.material is not None else None
                         for slot in evaluated.material_slots]
            mesh = bpy.data.meshes.new_from_object(
                evaluated, preserve_all_data_layers=True, depsgraph=depsgraph
            )
            meshes.append(mesh)
            if not mesh.vertices:
                continue
            for i, material in enumerate(mesh.materials):
                if material is not None and material.is_evaluated:
                    mesh.materials[i] = material.original
            obj = bpy.data.objects.new("ICON_" + src.name, mesh)
            collection.objects.link(obj)
            obj.matrix_world = matrix
            for i, material in enumerate(materials):
                if i < len(obj.material_slots):
                    obj.material_slots[i].link = "OBJECT"
                    obj.material_slots[i].material = material
            copies.append((obj, matrix))

        if not copies:
            raise RuntimeError("The selected meshes have no evaluated vertices.")
        ctx.view_layer.update()
        bounds = [matrix @ Vector(corner)
                  for obj, matrix in copies for corner in obj.bound_box]
        center = Vector(tuple((min(p[i] for p in bounds) + max(p[i] for p in bounds)) / 2
                              for i in range(3)))
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "8"
        scene.render.film_transparent = True
        scene.render.use_file_extension = True
        scene.render.use_compositing = False
        scene.render.use_sequencer = False

        writer.PREVIEW_SIZE = SIZE
        writer._apply_preview = lambda _collection, _png: True
        for angle in ANGLES:
            rotation = (Matrix.Translation(center)
                        @ Matrix.Rotation(radians(angle), 4, "Z")
                        @ Matrix.Translation(-center))
            for obj, original_matrix in copies:
                obj.matrix_world = rotation @ original_matrix
            ctx.view_layer.update()
            png = out_dir / ("icon_%03d.png" % angle)
            print("Anno icon: rendering", png.name, flush=True)
            success = writer._render_preview(scene, collection, png, ENGINE)
            if not success or not png_is_rgba(png, SIZE):
                raise RuntimeError(f"Could not create a valid RGBA PNG: {png.name}")
            written.append(png)
    finally:
        writer.PREVIEW_SIZE = old_size
        writer._apply_preview = old_apply_preview
        scene.world = old_world
        (camera, engine, resolution_x, resolution_y, filepath, shading_color,
         resolution_pct, file_format, color_mode, color_depth,
         transparent, extension, compositing, sequencer) = old_settings
        scene.camera = camera
        render.engine = engine
        render.resolution_x = resolution_x
        render.resolution_y = resolution_y
        render.filepath = filepath
        scene.display.shading.color_type = shading_color
        render.resolution_percentage = resolution_pct
        render.image_settings.file_format = file_format
        render.image_settings.color_mode = color_mode
        render.image_settings.color_depth = color_depth
        render.film_transparent = transparent
        render.use_file_extension = extension
        render.use_compositing = compositing
        render.use_sequencer = sequencer
        # Restore visibility even if the upstream renderer encountered an error.
        for obj, hide_render, hide_viewport in old_visibility:
            if obj.hide_render != hide_render:
                obj.hide_render = hide_render
            if obj.hide_viewport != hide_viewport:
                obj.hide_viewport = hide_viewport
        for obj in list(scene.objects):
            if obj.as_pointer() not in old_objects and (
                obj.name.startswith("ICON_") or obj.name.startswith("ANNO_PREVIEW")
            ):
                bpy.data.objects.remove(obj, do_unlink=True)
        if collection is not None:
            bpy.data.collections.remove(collection, do_unlink=True)
        for mesh in meshes:
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        # Also remove orphan temporary camera/light data if the renderer failed.
        for data in list(bpy.data.cameras):
            if data.as_pointer() not in old_cameras and data.users == 0 and data.name.startswith("ANNO_PREVIEW"):
                bpy.data.cameras.remove(data)
        for data in list(bpy.data.lights):
            if data.as_pointer() not in old_lights and data.users == 0 and data.name.startswith(("ANNO_PREVIEW", "ICON_FILL")):
                bpy.data.lights.remove(data)
        if world is not None and world.users == 0:
            bpy.data.worlds.remove(world)
        ctx.view_layer.update()
        for obj in ctx.view_layer.objects:
            desired = obj in old_selected
            if obj.select_get() != desired:
                obj.select_set(desired)
        ctx.view_layer.objects.active = old_active

    print("Anno icon: finished", out_dir, flush=True)
    if show_popup and not bpy.app.background:
        notify("Icon previews saved", [
            f"{len(written)} PNG files ({SIZE} x {SIZE} px)",
            "Output: next to the .blend file",
            out_dir.name,
            "The script did not save the source .blend.",
        ])
    return out_dir


if __name__ == "__main__":
    try:
        generate_icons()
    except Exception as exc:
        traceback.print_exc()
        if bpy.context.window and not bpy.app.background:
            notify("Icon rendering failed", [str(exc), "The script did not save the source .blend."], "ERROR")
        raise
